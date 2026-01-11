"""
시/도별 시/군/구, 읍/면/동 코드를 조회하여 출력하는 스크립트
"""
import asyncio
import json
import time
from urllib.parse import urlencode, unquote
import requests
from playwright.async_api import async_playwright


# API 엔드포인트
BASE_URL = "https://www.hira.or.kr"
SEARCH_SGGU_URL = f"{BASE_URL}/npay/rb/selectSgguCdList.do"
SEARCH_EMDONG_URL = f"{BASE_URL}/npay/rb/selectEmdongCdList.do"

# 시/도 코드 매핑 (건강보험심사평가원 공식 코드)
SIDO_CODES = {
    "서울": "11",
    "부산": "21",
    "대구": "22",
    "인천": "23",
    "광주": "24",
    "대전": "25",
    "울산": "26",
    "세종": "29",
    "경기": "31",
    "강원": "32",
    "충북": "33",
    "충남": "34",
    "전북": "35",
    "전남": "36",
    "경북": "37",
    "경남": "38",
    "제주": "39"
}

# requests 세션
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'application/json, text/javascript, */*; q=0.01',
    'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7',
    'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'X-Requested-With': 'XMLHttpRequest',
    'Origin': BASE_URL,
    'Referer': f'{BASE_URL}/npay/index.do'
})


async def get_csrf_token_with_playwright():
    """Playwright를 사용해서 CSRF 토큰과 쿠키를 획득"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        # 메인 페이지 방문
        await page.goto(f'{BASE_URL}/npay/index.do?pgmid=HIRAA030009000000')
        await page.wait_for_timeout(2000)

        # 쿠키 가져오기
        cookies = await context.cookies()
        cookie_dict = {cookie['name']: cookie['value'] for cookie in cookies}

        # CSRF 토큰 추출
        csrf_token = cookie_dict.get('CSRF_TOKEN', '')
        if csrf_token:
            csrf_token = unquote(csrf_token)

        await browser.close()

        return csrf_token, cookie_dict


async def fetch_all_region_codes():
    """모든 시/도의 시/군/구 및 읍/면/동 코드 조회"""

    print("CSRF 토큰 획득 중...")
    csrf_token, cookies = await get_csrf_token_with_playwright()
    print(f"CSRF 토큰: {csrf_token[:20]}...")

    # 쿠키 설정
    for name, value in cookies.items():
        session.cookies.set(name, value)

    all_sggu_codes = {}
    all_emdong_codes = {}

    for sido_name, sido_cd in SIDO_CODES.items():
        print(f"\n{'='*60}")
        print(f"시/도: {sido_name} ({sido_cd})")
        print(f"{'='*60}")

        # 시/군/구 목록 조회
        params = [
            ('_csrf', csrf_token),
            ('@d1#sidoCd', sido_cd),
            ('@d1#sgguCd', ''),
            ('@d1#emdongCd', ''),
            ('@d#', '@d1#'),
            ('@d1#', 'dmParam'),
            ('@d1#tp', 'dm')
        ]
        payload = urlencode(params)

        try:
            response = session.post(SEARCH_SGGU_URL, data=payload)
            sggu_data = response.json()
            sggu_list = sggu_data.get('dsSgguCdList', [])

            print(f"\n시/군/구 목록 ({len(sggu_list)}개):")
            for sggu in sggu_list:
                sggu_name = sggu.get('commCdNm', '')
                sggu_code = sggu.get('commCd', '')
                print(f"  {sggu_name}: {sggu_code}")

                # 전체 코드 딕셔너리에 추가
                if sggu_name and sggu_code:
                    all_sggu_codes[sggu_name] = sggu_code

                # 각 시/군/구에 대해 읍/면/동 목록 조회 (처음 2개만 샘플로)
                if sggu_code and sggu_list.index(sggu) < 2:
                    emdong_params = [
                        ('_csrf', csrf_token),
                        ('@d1#sidoCd', sido_cd),
                        ('@d1#sgguCd', sggu_code),
                        ('@d1#emdongCd', ''),
                        ('@d#', '@d1#'),
                        ('@d1#', 'dmParam'),
                        ('@d1#tp', 'dm')
                    ]
                    emdong_payload = urlencode(emdong_params)

                    try:
                        emdong_response = session.post(SEARCH_EMDONG_URL, data=emdong_payload)
                        emdong_data = emdong_response.json()
                        emdong_list = emdong_data.get('dsEmdongCdList', [])

                        if emdong_list:
                            print(f"    읍/면/동 목록 ({len(emdong_list)}개) - 처음 5개만 표시:")
                            for emdong in emdong_list[:5]:
                                emdong_name = emdong.get('commCdNm', '')
                                emdong_code = emdong.get('commCd', '')
                                print(f"      {emdong_name}: {emdong_code}")

                                # 전체 코드 딕셔너리에 추가
                                if emdong_name and emdong_code:
                                    key = f"{sggu_name}_{emdong_name}"
                                    all_emdong_codes[key] = emdong_code

                        time.sleep(0.2)  # API 부하 방지

                    except Exception as e:
                        print(f"    읍/면/동 조회 실패: {e}")

            time.sleep(0.3)  # API 부하 방지

        except Exception as e:
            print(f"시/군/구 조회 실패: {e}")

    # 결과를 파일로 저장
    print(f"\n\n{'='*60}")
    print("Python 코드 형식으로 출력:")
    print(f"{'='*60}\n")

    print("# 시/군/구 코드 매핑")
    print("SGGU_CODES = {")
    for name, code in sorted(all_sggu_codes.items()):
        print(f'    "{name}": "{code}",')
    print("}")

    print(f"\n총 {len(all_sggu_codes)}개의 시/군/구 코드가 조회되었습니다.")
    print(f"총 {len(all_emdong_codes)}개의 읍/면/동 코드가 조회되었습니다. (샘플)")

    result = {
        "sido_codes": SIDO_CODES,
        "sggu_codes": all_sggu_codes,
        "emdong_codes": all_emdong_codes,
    }

    with open('/Users/present/Documents/project/kk/data/region_codes.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n결과가 data/region_codes.json 파일로 저장되었습니다.")


if __name__ == '__main__':
    asyncio.run(fetch_all_region_codes())
