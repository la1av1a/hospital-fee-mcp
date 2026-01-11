import asyncio
import re
import time
from typing import Optional, Dict
from urllib.parse import unquote
import httpx
from playwright.async_api import async_playwright

from .settings import MAIN_PAGE_URL, CSRF_CACHE_EXPIRY, CSRF_LOG_PATH
from common.logging_config import get_logger
from common.settings import DEBUG

logger = get_logger("csrf")


class CsrfSessionManager:
    def __init__(self):
        self._token: Optional[str] = None
        self._cookies: Dict[str, str] = {}
        self._fetched_at: float = 0
        self._expiry: float = CSRF_CACHE_EXPIRY
        self._lock = asyncio.Lock()
        self._http_client: Optional[httpx.AsyncClient] = None

    def set_http_client(self, client: httpx.AsyncClient):
        self._http_client = client

    async def get_token(self) -> str:
        current_time = time.time()

        if self._token and (current_time - self._fetched_at) < self._expiry:
            logger.debug("캐시된 CSRF 토큰 사용")
            self._log_source("cache", True)
            return self._token

        async with self._lock:
            current_time = time.time()
            if self._token and (current_time - self._fetched_at) < self._expiry:
                self._log_source("cache", True)
                return self._token

            return await self._fetch_token()

    def invalidate(self):
        logger.info("CSRF 토큰 캐시 무효화")
        self._token = None

    async def _fetch_token(self) -> str:
        logger.debug("새 CSRF 토큰 가져오기")

        try:
            token = await self._fetch_token_httpx()
            if token:
                self._log_source("httpx", True)
                return token
        except Exception as e:
            logger.warning(f"HTTPX 토큰 획득 실패: {e}")

        try:
            token = await self._fetch_token_playwright()
            if token:
                self._log_source("playwright", True)
                return token
        except Exception as e:
            logger.error(f"Playwright 토큰 획득 실패: {e}")

        return ""

    async def _fetch_token_httpx(self) -> str:
        if not self._http_client:
            logger.warning("CSRF 토큰 획득용 HTTP 클라이언트가 설정되지 않았습니다")
            return ""

        response = await self._http_client.get(MAIN_PAGE_URL)
        cookie_dict = dict(response.cookies)
        csrf_token = self._extract_csrf_from_cookies(cookie_dict)

        if not csrf_token and response.text:
            csrf_token = self._extract_csrf_from_html(response.text)

        if csrf_token:
            csrf_token = unquote(csrf_token)
            self._update_token(csrf_token, cookie_dict)

        return csrf_token or ""

    async def _fetch_token_playwright(self) -> str:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()

            await page.goto(MAIN_PAGE_URL)
            await page.wait_for_timeout(2000)

            cookies = await context.cookies()
            cookie_dict = {cookie['name']: cookie['value'] for cookie in cookies}

            csrf_token = self._extract_csrf_from_cookies(cookie_dict)
            if csrf_token:
                csrf_token = unquote(csrf_token)

            await browser.close()

            if csrf_token:
                self._update_token(csrf_token, cookie_dict)

            return csrf_token or ""

    def _update_token(self, token: str, cookies: Dict[str, str]):
        self._token = token
        self._cookies = cookies
        self._fetched_at = time.time()

        if self._http_client:
            for name, value in cookies.items():
                self._http_client.cookies.set(name, value)
            logger.debug(f"httpx 클라이언트에 쿠키 {len(cookies)}개 설정")

    @staticmethod
    def _extract_csrf_from_cookies(cookies: Dict[str, str]) -> str:
        for key in ("CSRF_TOKEN", "CSRF-TOKEN", "XSRF-TOKEN"):
            if key in cookies:
                return cookies[key]
        for key, value in cookies.items():
            if "csrf" in key.lower():
                return value
        return ""

    @staticmethod
    def _extract_csrf_from_html(html: str) -> str:
        patterns = [
            r'name=["\']_csrf["\']\s+content=["\']([^"\']+)["\']',
            r'name=["\']csrf["\']\s+content=["\']([^"\']+)["\']',
            r'name=["\']_csrf["\']\s+value=["\']([^"\']+)["\']',
            r'name=["\']csrf["\']\s+value=["\']([^"\']+)["\']',
            r'CSRF_TOKEN["\']?\s*[:=]\s*["\']([^"\']+)["\']',
            r'csrfToken["\']?\s*[:=]\s*["\']([^"\']+)["\']',
        ]
        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                return match.group(1)
        return ""

    def _log_source(self, source: str, token_present: bool):
        if not DEBUG:
            return

        try:
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
            with open(CSRF_LOG_PATH, "a") as f:
                f.write(f"{timestamp} 출처={source} 토큰_존재={token_present}\n")
        except Exception as e:
            logger.warning(f"CSRF 로그 기록 실패: {e}")
