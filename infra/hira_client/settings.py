from pathlib import Path
from common.settings import LOG_DIR

BASE_URL = "https://www.hira.or.kr"
MAIN_PAGE_URL = f"{BASE_URL}/npay/index.do?pgmid=HIRAA030009000000"
SEARCH_HOSPITAL_URL = f"{BASE_URL}/npay/com/co/selectNpayYadmListByConditionWithPaging.do"
SEARCH_FEES_URL = f"{BASE_URL}/npay/rb/selectNpayDamtPubList.do"
SEARCH_SGGU_URL = f"{BASE_URL}/npay/rb/selectSgguCdList.do"
SEARCH_EMDONG_URL = f"{BASE_URL}/npay/rb/selectEmdongCdList.do"
SEARCH_NPAYCD_URL = f"{BASE_URL}/npay/rb/selectNpayCdListInclLdivCd.do"

HTTP_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'Accept': '*/*',
    'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7',
    'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'X-Requested-With': 'XMLHttpRequest',
    'Origin': BASE_URL,
    'Referer': f'{BASE_URL}/npay/index.do?pgmid=HIRAA030009000000',
    'DNT': '1',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin'
}

CSRF_CACHE_EXPIRY = 3600
HTTP_TIMEOUT = None
HTTP_FOLLOW_REDIRECTS = True

CSRF_LOG_PATH = LOG_DIR / "csrf.log"
