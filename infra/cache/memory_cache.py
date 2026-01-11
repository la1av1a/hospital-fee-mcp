"""
간단한 메모리 캐시 구현
TTL(Time To Live) 기반 캐싱
"""
import time
from typing import Any, Optional, Dict
from dataclasses import dataclass
from threading import Lock


@dataclass
class CacheItem:
    value: Any
    expires_at: float


class MemoryCache:
    def __init__(self, default_ttl: int = 300):
        """
        Args:
            default_ttl: 기본 캐시 만료 시간 (초), 기본값 5분
        """
        self._cache: Dict[str, CacheItem] = {}
        self._default_ttl = default_ttl
        self._lock = Lock()

    def get(self, key: str) -> Optional[Any]:
        """캐시에서 값 조회"""
        with self._lock:
            item = self._cache.get(key)
            if item is None:
                return None

            # 만료 체크
            if time.time() > item.expires_at:
                del self._cache[key]
                return None

            return item.value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """캐시에 값 저장"""
        if ttl is None:
            ttl = self._default_ttl

        expires_at = time.time() + ttl

        with self._lock:
            self._cache[key] = CacheItem(value=value, expires_at=expires_at)

    def delete(self, key: str) -> None:
        """캐시에서 값 삭제"""
        with self._lock:
            self._cache.pop(key, None)

    def clear(self) -> None:
        """모든 캐시 삭제"""
        with self._lock:
            self._cache.clear()

    def cleanup(self) -> int:
        """만료된 캐시 항목 정리, 삭제된 항목 수 반환"""
        current_time = time.time()
        deleted_count = 0

        with self._lock:
            expired_keys = [
                key for key, item in self._cache.items()
                if current_time > item.expires_at
            ]

            for key in expired_keys:
                del self._cache[key]
                deleted_count += 1

        return deleted_count

    def stats(self) -> Dict[str, int]:
        """캐시 통계"""
        with self._lock:
            return {
                "total_items": len(self._cache),
                "expired_items": sum(
                    1 for item in self._cache.values()
                    if time.time() > item.expires_at
                )
            }
