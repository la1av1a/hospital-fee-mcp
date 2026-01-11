import asyncio
import hashlib
import json
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode
import httpx

from .settings import (
    SEARCH_HOSPITAL_URL,
    SEARCH_FEES_URL,
    SEARCH_SGGU_URL,
    SEARCH_NPAYCD_URL,
    HTTP_HEADERS,
    HTTP_TIMEOUT,
    HTTP_FOLLOW_REDIRECTS,
)
from infra.cache import MemoryCache
from common.logging_config import get_logger

logger = get_logger("hira")


class HiraClient:
    def __init__(self, csrf_manager, http_client: Optional[httpx.AsyncClient] = None):
        self._csrf = csrf_manager
        self._http_client = http_client
        self._lock = asyncio.Lock()
        self._cache = MemoryCache(default_ttl=300)  # 5분 캐시

    def _generate_cache_key(self, prefix: str, **kwargs) -> str:
        """캐시 키 생성"""
        key_data = json.dumps(kwargs, sort_keys=True)
        hash_key = hashlib.md5(key_data.encode()).hexdigest()
        return f"{prefix}:{hash_key}"

    async def get_http_client(self) -> httpx.AsyncClient:
        if self._http_client is None:
            async with self._lock:
                if self._http_client is None:
                    self._http_client = httpx.AsyncClient(
                        headers=HTTP_HEADERS,
                        timeout=HTTP_TIMEOUT,
                        follow_redirects=HTTP_FOLLOW_REDIRECTS,
                    )
                    logger.debug("HTTP 클라이언트 생성")
        return self._http_client

    async def search_hospitals(self, hospital_name: str) -> List[Dict[str, Any]]:
        csrf_token = await self._csrf.get_token()

        params = [
            ('_csrf', csrf_token),
            ('@d1#totalRowCount', '0'),
            ('@d1#pageRowCount', '5'),
            ('@d1#viewPageCount', '5'),
            ('@d1#currentPageIndex', '1'),
            ('@d1#condGbn', '2'),
            ('@d1#condVal', hospital_name),
            ('@d1#xaxs', '127.9805464'),
            ('@d1#yaxs', '37.3223985'),
            ('@d#', '@d1#'),
            ('@d1#', 'dmPageInfo'),
            ('@d1#tp', 'dm')
        ]

        payload = urlencode(params)

        client = await self.get_http_client()
        response = await client.post(SEARCH_HOSPITAL_URL, data=payload)
        response.raise_for_status()

        data = response.json()

        if 'ERRMSGINFO' in data:
            logger.warning("API 오류 감지, CSRF 토큰 갱신")
            self._csrf.invalidate()
            csrf_token = await self._csrf.get_token()
            params[0] = ('_csrf', csrf_token)
            payload = urlencode(params)
            response = await client.post(SEARCH_HOSPITAL_URL, data=payload)
            data = response.json()

        hospitals = []

        if 'dsList' in data:
            for idx, item in enumerate(data['dsList']):
                hospitals.append({
                    "index": idx,
                    "ykiho": item.get('ykiho', ''),
                    "name": item.get('yadmNm', ''),
                    "type": item.get('recuClCdNm', ''),
                    "address": item.get('addr', ''),
                    "distance": item.get('distance', '')
                })

        return hospitals

    async def get_hospital_fees(self, ykiho: str, hospital_name: str) -> Dict[str, Any]:
        csrf_token = await self._csrf.get_token()

        params = [
            ('_csrf', csrf_token),
            ('@d1#sidoCd', ''),
            ('@d1#sgguCd', ''),
            ('@d1#emdongCd', ''),
            ('@d1#sidoNm', ''),
            ('@d1#sgguNm', ''),
            ('@d1#emdongNm', ''),
            ('@d1#clCd', ''),
            ('@d1#yadmNm', hospital_name),
            ('@d1#npayCdNm', ''),
            ('@d1#npayCds', ''),
            ('@d1#npayLdivCd', ''),
            ('@d1#ykiho', ykiho),
            ('@d1#totalRowCount', '0'),
            ('@d1#pageRowCount', '100'),
            ('@d1#viewPageCount', '5'),
            ('@d1#currentPageIndex', '1'),
            ('@d1#sortOrd', ''),
            ('@d1#npayCd', ''),
            ('@d1#xPos', '127.98055'),
            ('@d1#yPos', '37.32240'),
            ('@d1#isDev', 'N'),
            ('@d1#schType', 'hosp'),
            ('@d1#schDtlTxt', ''),
            ('@d#', '@d1#'),
            ('@d1#', 'dmParam'),
            ('@d1#tp', 'dm')
        ]

        payload = urlencode(params)

        client = await self.get_http_client()
        response = await client.post(SEARCH_FEES_URL, data=payload)
        response.raise_for_status()

        data = response.json()

        if 'ERRMSGINFO' in data:
            logger.warning("API 오류 감지, CSRF 토큰 갱신")
            self._csrf.invalidate()
            csrf_token = await self._csrf.get_token()
            params[0] = ('_csrf', csrf_token)
            payload = urlencode(params)
            response = await client.post(SEARCH_FEES_URL, data=payload)
            data = response.json()

        result = {
            "hospital_info": {},
            "total_count": 0,
            "fees": []
        }

        if 'dsNpayDamtPubList' in data and len(data['dsNpayDamtPubList']) > 0:
            first_item = data['dsNpayDamtPubList'][0]
            result["hospital_info"] = {
                "name": first_item.get('yadmNm', ''),
                "type": first_item.get('clCdNm', ''),
                "location": f"{first_item.get('sidoCdNm', '')} {first_item.get('sgguCdNm', '')}",
                "address": first_item.get('addr', ''),
                "phone": first_item.get('yadmGdTelnoTxt', ''),
                "ykiho": ykiho
            }

            result["total_count"] = first_item.get('totCnt', 0)

            for item in data['dsNpayDamtPubList']:
                result["fees"].append({
                    "category": item.get('npayMdivCdNm', ''),
                    "subcategory": item.get('npaySdivCdNm', ''),
                    "item_name": item.get('npayCdNm', ''),
                    "detail": item.get('npayDtlDivCdNm', ''),
                    "min_price": item.get('minPrc', 0),
                    "max_price": item.get('maxPrc', 0),
                    "remark": item.get('rmkTxt', ''),
                    "published_date": item.get('pubYm', '')
                })

        return result

    async def search_sggu_codes(self, sido_cd: str) -> List[Dict[str, str]]:
        csrf_token = await self._csrf.get_token()

        params = [
            ('_csrf', csrf_token),
            ('sidoCd', sido_cd),
            ('@d#', '@d1#'),
            ('@d1#', 'dmComm'),
            ('@d1#tp', 'dm')
        ]

        payload = urlencode(params)

        client = await self.get_http_client()
        response = await client.post(SEARCH_SGGU_URL, data=payload)
        response.raise_for_status()

        data = response.json()
        sggu_list = data.get('dsSgguCdList', [])

        return sggu_list

    async def search_npay_codes(self, keyword: str) -> List[Dict[str, str]]:
        csrf_token = await self._csrf.get_token()

        params = [
            ('_csrf', csrf_token),
            ('@d1#keyword', keyword),
            ('@d1#npayLdivCd', ''),
            ('@d1#totalRowCount', '0'),
            ('@d1#pageRowCount', '9999'),
            ('@d1#viewPageCount', '5'),
            ('@d1#currentPageIndex', '1'),
            ('@d#', '@d1#'),
            ('@d1#', 'dmParam'),
            ('@d1#tp', 'dm')
        ]

        payload = urlencode(params)

        client = await self.get_http_client()
        response = await client.post(SEARCH_NPAYCD_URL, data=payload)
        response.raise_for_status()

        data = response.json()
        npay_list = data.get('dsNpayCdList', [])

        return npay_list

    async def search_fees_by_item(
        self,
        item_name: str,
        sido_cd: str = "",
        sggu_cd: str = "",
        sido_name: str = "",
        sggu_name: str = "",
        emdong_name: str = "",
        hospital_type: str = "",
        npay_cds: List[str] = None,
    ) -> List[Dict[str, Any]]:
        # 캐시 키 생성
        cache_key = self._generate_cache_key(
            "search_fees",
            item_name=item_name,
            sido_cd=sido_cd,
            sggu_cd=sggu_cd,
            sido_name=sido_name,
            sggu_name=sggu_name,
            emdong_name=emdong_name,
            hospital_type=hospital_type,
            npay_cds=npay_cds or []
        )

        # 캐시 확인
        cached_result = self._cache.get(cache_key)
        if cached_result is not None:
            logger.debug(f"캐시 적중: {item_name} ({sido_name} {sggu_name})")
            return cached_result

        logger.debug(f"캐시 미스: {item_name} ({sido_name} {sggu_name})")

        csrf_token = await self._csrf.get_token()

        if npay_cds is None:
            npay_cds = []

        actual_sido_cd = sggu_cd[:2] if sggu_cd else sido_cd

        params = [
            ('_csrf', csrf_token),
            ('@d1#sidoCd', actual_sido_cd),
            ('@d1#sgguCd', sggu_cd),
            ('@d1#emdongCd', ''),
            ('@d1#sidoNm', sido_name),
            ('@d1#sgguNm', sggu_name),
            ('@d1#emdongNm', emdong_name),
            ('@d1#clCd', hospital_type),
            ('@d1#yadmNm', ''),
            ('@d1#npayCdNm', item_name),
            ('@d1#npayCds', ','.join(npay_cds)),
            ('@d1#npayLdivCd', ''),
            ('@d1#ykiho', ''),
            ('@d1#totalRowCount', '0'),
            ('@d1#pageRowCount', '100'),
            ('@d1#viewPageCount', '5'),
            ('@d1#currentPageIndex', '1'),
            ('@d1#sortOrd', ''),
            ('@d1#npayCd', ''),
            ('@d1#xPos', '127.98055'),
            ('@d1#yPos', '37.32240'),
            ('@d1#isDev', 'N'),
            ('@d1#schType', 'npay'),
            ('@d1#schDtlTxt', ''),
            ('@d#', '@d1#'),
            ('@d1#', 'dmParam'),
            ('@d1#tp', 'dm')
        ]

        payload = urlencode(params)

        client = await self.get_http_client()
        response = await client.post(SEARCH_FEES_URL, data=payload)
        response.raise_for_status()

        data = response.json()

        if 'ERRMSGINFO' in data:
            logger.warning("API 오류 감지, CSRF 토큰 갱신")
            self._csrf.invalidate()
            csrf_token = await self._csrf.get_token()
            params[0] = ('_csrf', csrf_token)
            payload = urlencode(params)
            response = await client.post(SEARCH_FEES_URL, data=payload)
            data = response.json()

        results = []

        if 'dsNpayDamtPubList' in data:
            for item in data['dsNpayDamtPubList']:
                results.append({
                    "hospital_name": item.get('yadmNm', ''),
                    "hospital_type": item.get('clCdNm', ''),
                    "location": f"{item.get('sidoCdNm', '')} {item.get('sgguCdNm', '')}".strip(),
                    "item_name": item.get('npayCdNm', ''),
                    "category": item.get('npayMdivCdNm', ''),
                    "subcategory": item.get('npaySdivCdNm', ''),
                    "min_price": item.get('minPrc', 0),
                    "max_price": item.get('maxPrc', 0),
                    "ykiho": item.get('ykiho', ''),
                    "phone": item.get('yadmGdTelnoTxt', ''),
                    "address": item.get('addr', '')
                })

        # 결과를 캐시에 저장
        self._cache.set(cache_key, results)
        logger.debug(f"검색 결과 캐시에 저장: {item_name} ({sido_name} {sggu_name}) {len(results)}건")

        return results

    async def close(self):
        if self._http_client:
            await self._http_client.aclose()
            logger.debug("HTTP 클라이언트 종료")
