import json
from infra.hira_client.csrf import CsrfSessionManager
from infra.hira_client.hira_api import HiraClient
from .region_codes import get_region_code_store
from .constants import DISCLAIMER
from common.logging_config import get_logger

logger = get_logger("services")


class HospitalFeeService:
    def __init__(self, csrf_manager: CsrfSessionManager, hira_client: HiraClient):
        self._csrf = csrf_manager
        self._hira = hira_client

    async def search_hospitals(self, hospital_name: str) -> str:
        try:
            hospitals = await self._hira.search_hospitals(hospital_name)

            if not hospitals:
                return json.dumps({
                    "success": False,
                    "message": f"'{hospital_name}' 검색 결과가 없습니다.",
                    "hospitals": []
                }, ensure_ascii=False, indent=2)

            return json.dumps({
                "success": True,
                "message": f"{len(hospitals)}개의 병원을 찾았습니다. get_hospital_fee 도구로 원하는 병원의 수가를 조회하세요.",
                "hospitals": hospitals
            }, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.error(f"병원 검색 오류: {e}")
            return json.dumps({
                "success": False,
                "error": str(e),
                "hospitals": []
            }, ensure_ascii=False, indent=2)

    async def get_hospital_fee(self, hospital_name: str, hospital_index: int) -> str:
        try:
            hospitals = await self._hira.search_hospitals(hospital_name)

            if not hospitals:
                return self._dump_with_disclaimer({
                    "success": False,
                    "error": f"'{hospital_name}' 검색 결과가 없습니다."
                })

            if hospital_index >= len(hospitals):
                return self._dump_with_disclaimer({
                    "success": False,
                    "error": f"잘못된 인덱스: {hospital_index}. 총 {len(hospitals)}개의 병원이 검색되었습니다."
                })

            selected_hospital = hospitals[hospital_index]
            ykiho = selected_hospital['ykiho']

            fees_data = await self._hira.get_hospital_fees(ykiho, hospital_name)

            return self._dump_with_disclaimer({
                "success": True,
                "data": fees_data
            })

        except Exception as e:
            logger.error(f"수가 조회 오류: {e}")
            return self._dump_with_disclaimer({
                "success": False,
                "error": str(e)
            })

    async def search_item_by_name(
        self,
        item_name: str,
        sido_name: str = "",
        sggu_name: str = "",
        emdong_name: str = "",
        hospital_type: str = "",
    ) -> str:
        try:
            logger.debug(f"항목 검색: {item_name} ({sido_name} {sggu_name})")

            region_store = await get_region_code_store()

            sido_cd = ""
            if sido_name:
                sido_cd = region_store.get_sido_code(sido_name)
                if not sido_cd:
                    logger.warning(f"시도 코드 없음: {sido_name}")

            sggu_cd = ""
            if sggu_name:
                sggu_cd = region_store.get_sggu_code(sggu_name)
                if not sggu_cd:
                    logger.warning(f"시군구 코드 없음: {sggu_name}")

                    if sido_cd:
                        try:
                            sggu_list = await self._hira.search_sggu_codes(sido_cd)
                            for sggu in sggu_list:
                                if sggu.get('commCdNm') == sggu_name:
                                    sggu_cd = sggu.get('commCd', '')
                                    logger.debug(f"API에서 시군구 코드 조회: {sggu_name} -> {sggu_cd}")
                                    break
                        except Exception as e:
                            logger.warning(f"시군구 코드 조회 실패: {e}")

            npay_list = await self._hira.search_npay_codes(item_name)

            if not npay_list:
                available_items = [npay.get('npayKorNm', '') for npay in npay_list[:10]]
                return self._dump_with_disclaimer({
                    "success": False,
                    "message": f"'{item_name}' 항목을 찾을 수 없습니다. 사용 가능한 항목 예시 (처음 10개): {available_items}",
                    "items": []
                })

            npay_cds = []
            matched_items = []
            for npay in npay_list:
                npay_kor_nm = npay.get('npayKorNm', '')
                if item_name in npay_kor_nm:
                    npay_cds.append(npay.get('npayCd', ''))
                    matched_items.append(npay_kor_nm)

            if not npay_cds:
                available_items = [npay.get('npayKorNm', '') for npay in npay_list[:10]]
                return self._dump_with_disclaimer({
                    "success": False,
                    "message": f"'{item_name}' 항목을 찾을 수 없습니다. 사용 가능한 항목 예시 (처음 10개): {available_items}",
                    "items": []
                })

            actual_sido_cd = sggu_cd[:2] if sggu_cd else sido_cd

            results = await self._hira.search_fees_by_item(
                item_name=item_name,
                sido_cd=actual_sido_cd,
                sggu_cd=sggu_cd,
                sido_name=sido_name,
                sggu_name=sggu_name,
                emdong_name=emdong_name,
                hospital_type=hospital_type,
                npay_cds=npay_cds,
            )

            result_json = self._dump_with_disclaimer({
                "success": True if results else False,
                "message": f"'{item_name}' 항목으로 {len(results)}개의 병원을 찾았습니다.",
                "total_count": len(results),
                "items": results
            })

            return result_json

        except Exception as e:
            logger.error(f"항목 검색 오류: {e}")
            return self._dump_with_disclaimer({
                "success": False,
                "error": str(e),
                "items": []
            })

    def _dump_with_disclaimer(self, payload: dict) -> str:
        payload_with_disclaimer = dict(payload)
        payload_with_disclaimer["disclaimer"] = DISCLAIMER
        return json.dumps(payload_with_disclaimer, ensure_ascii=False, indent=2)
