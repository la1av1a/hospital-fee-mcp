import json
from pathlib import Path
from typing import Dict, Optional, List
import asyncio

from common.logging_config import get_logger

logger = get_logger("region_codes")

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"


class RegionCodeStore:
    def __init__(self, data_file: Optional[Path] = None):
        self._data_file = data_file or (DATA_DIR / "region_codes.json")
        self._sido_codes: Dict[str, str] = {}
        self._sggu_codes: Dict[str, str] = {}
        self._lock = asyncio.Lock()
        self._loaded = False

    async def load(self):
        async with self._lock:
            if self._loaded:
                return

            with open(self._data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self._sido_codes = data.get('sido_codes', {})

            aliases = {
                "전국": "00",
                "서울": "11", "서울특별시": "11",
                "부산": "21", "부산광역시": "21",
                "대구": "22", "대구광역시": "22",
                "인천": "23", "인천광역시": "23",
                "광주": "24", "광주광역시": "24",
                "대전": "25", "대전광역시": "25",
                "울산": "26", "울산광역시": "26",
                "세종": "29", "세종특별자치시": "29",
                "경기": "31", "경기도": "31",
                "강원": "32", "강원도": "32",
                "충북": "33", "충청북도": "33",
                "충남": "34", "충청남도": "34",
                "전북": "35", "전라북도": "35",
                "전남": "36", "전라남도": "36",
                "경북": "37", "경상북도": "37",
                "경남": "38", "경상남도": "38",
                "제주": "39", "제주특별자치도": "39"
            }
            self._sido_codes.update(aliases)

            self._sggu_codes = data.get('sggu_codes', {})

            self._loaded = True
            logger.info(f"시도 코드 {len(self._sido_codes)}개, 시군구 코드 {len(self._sggu_codes)}개 로드")

    def get_sido_code(self, sido_name: str) -> Optional[str]:
        return self._sido_codes.get(sido_name)

    def get_sggu_code(self, sggu_name: str) -> Optional[str]:
        return self._sggu_codes.get(sggu_name)

    def search_sggu_by_prefix(self, prefix: str) -> List[Dict[str, str]]:
        results = []
        for name, code in self._sggu_codes.items():
            if code.startswith(prefix):
                results.append({"name": name, "code": code})
        return results

    def get_all_sido_names(self) -> List[str]:
        return list(self._sido_codes.keys())

    def get_all_sggu_names(self) -> List[str]:
        return list(self._sggu_codes.keys())


_region_code_store: Optional[RegionCodeStore] = None
_store_lock = asyncio.Lock()


async def get_region_code_store() -> RegionCodeStore:
    global _region_code_store

    if _region_code_store is None:
        async with _store_lock:
            if _region_code_store is None:
                _region_code_store = RegionCodeStore()
                await _region_code_store.load()

    return _region_code_store
