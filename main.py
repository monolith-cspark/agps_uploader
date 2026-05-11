import os
import time
import requests
import urllib3
import configparser
import base64
from datetime import datetime
from urllib.parse import quote

# 1. 환경 설정 및 상수 로드
config = configparser.ConfigParser()
config.read('config.ini', encoding='utf-8')

# [ASSISTNOW 매크로]
ASSISTNOW_URL = config['ASSISTNOW']['URL']
DOWNLOAD_RETRY = config.getint('ASSISTNOW', 'RETRY_COUNT')
RETRY_DELAY = config.getint('ASSISTNOW', 'RETRY_DELAY')

# [NAS/WebDAV 매크로]
WEBDAV_BASE_URL = config['NAS']['BASE_URL']
RAW_BASIC_AUTH = config['NAS']['BASIC_AUTH']
VERIFY_SSL = config.getboolean('NAS', 'VERIFY_SSL')

# [LOCAL 매크로]
LOCAL_TEMP_DIR = config['LOCAL']['TEMP_DIR']

# SSL 경고 비활성화 (VERIFY_SSL이 False일 경우)
if not VERIFY_SSL:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- [유틸리티 함수] ---

def get_auth_header(raw_auth_string):
    """C++의 'Basic ' + base64Encode(basicAuth) 로직 재현"""
    if not raw_auth_string:
        return None
    encoded_bytes = base64.b64encode(raw_auth_string.encode('utf-8'))
    return f"Basic {encoded_bytes.decode('utf-8')}"

# 공통 헤더 (C++ asyncUploadHttpsRequest 로직 기반)
COMMON_HEADERS = {
    "User-Agent": "Boost.Beast/331",
    "Accept": "*/*",
    "Authorization": get_auth_header(RAW_BASIC_AUTH)
}

def make_full_url(relative_path):
    """C++ encodePathSegments 로직 반영 (URL 인코딩 포함)"""
    base = WEBDAV_BASE_URL.rstrip('/')
    segments = [quote(s) for s in relative_path.split('/') if s]
    return f"{base}/{'/'.join(segments)}"

# --- [주요 비즈니스 로직] ---

def ensure_webdav_path(relative_dir_path):
    """C++ webDavEnsureCollectionPath: 계층적 MKCOL 생성"""
    segments = [s for s in relative_dir_path.split('/') if s]
    accumulated = ""
    for segment in segments:
        accumulated += f"/{segment}"
        url = make_full_url(accumulated)
        try:
            # MKCOL 요청 (201: 생성됨, 405: 이미 존재함)
            response = requests.request("MKCOL", url, headers=COMMON_HEADERS, verify=VERIFY_SSL, timeout=10)
            if response.status_code not in [201, 405]:
                print(f"[-] MKCOL 실패: {url} (HTTP {response.status_code})")
                return False
        except Exception as e:
            print(f"[-] WebDAV 경로 생성 중 연결 오류: {e}")
            return False
    return True

def download_agps():
    """파일 존재 확인 후 다운로드 (재시도 로직 포함)"""
    now = datetime.now()
    filename = f"{now.strftime('%Y%m%d')}_assistnow.ubx"
    local_path = os.path.join(LOCAL_TEMP_DIR, filename)

    # 1. 로컬 파일 존재 확인
    if os.path.exists(local_path):
        print(f"[*] 금일 데이터가 이미 존재합니다: {local_path}")
        return local_path, now

    os.makedirs(LOCAL_TEMP_DIR, exist_ok=True)

    # 2. 다운로드 시도
    for i in range(DOWNLOAD_RETRY):
        try:
            print(f"[*] AssistNow 다운로드 시도 {i+1}/{DOWNLOAD_RETRY}...")
            r = requests.get(ASSISTNOW_URL, timeout=30)
            r.raise_for_status()
            
            with open(local_path, 'wb') as f:
                f.write(r.content)
            print(f"[+] 다운로드 성공: {local_path}")
            return local_path, now
        except Exception as e:
            print(f"[-] 다운로드 실패: {e}")
            if i < DOWNLOAD_RETRY - 1:
                time.sleep(RETRY_DELAY)
    
    return None, None

def check_today_data_exists_on_nas():
    """NAS에 오늘 날짜의 AGPS 파일이 이미 있는지 확인"""
    now = datetime.now()
    filename = f"{now.strftime('%Y%m%d')}_assistnow.ubx"
    relative_file_path = f"{now.strftime('%Y/%m')}/{filename}"
    url = make_full_url(relative_file_path)

    try:
        response = requests.head(url, headers=COMMON_HEADERS, verify=VERIFY_SSL, timeout=10)
        if response.status_code == 200:
            print(f"[*] NAS에 오늘 데이터가 이미 있어 다운로드를 건너뜁니다: {url}")
            return True
        if response.status_code == 404:
            return False
        print(f"[-] NAS 파일 확인 실패 (HTTP {response.status_code}), 다운로드를 계속 진행합니다: {url}")
        return False
    except Exception as e:
        print(f"[-] NAS 파일 확인 중 예외 발생, 다운로드를 계속 진행합니다: {e}")
        return False

def upload_to_nas(local_file, file_date):
    """날짜별 폴더(yyyy/mm) 생성 및 파일 업로드"""
    # 날짜별 상대 경로 생성
    dir_path = file_date.strftime("%Y/%m")
    filename = os.path.basename(local_file)
    relative_file_path = f"{dir_path}/{filename}"

    # 1. 원격지 경로 확인 및 생성 (MKCOL)
    if not ensure_webdav_path(dir_path):
        print("[-] NAS 경로 생성 실패로 업로드를 중단합니다.")
        return

    # 2. 파일 업로드 (PUT)
    url = make_full_url(relative_file_path)
    try:
        with open(local_file, 'rb') as f:
            headers = COMMON_HEADERS.copy()
            headers["Content-Type"] = "text/csv" # C++ 코드와 동일하게 설정
            
            response = requests.put(url, data=f, headers=headers, verify=VERIFY_SSL, timeout=60)
            
        if 200 <= response.status_code < 300:
            print(f"[+] NAS 업로드 완료: {url}")
        else:
            print(f"[-] NAS 업로드 실패 (HTTP {response.status_code}): {url}")
    except Exception as e:
        print(f"[-] NAS 업로드 중 오류 발생: {e}")

# --- [메인 실행부] ---
if __name__ == "__main__":
    print(f"--- agps_uploader 시작 ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')}) ---")

    # 1. 다운로드 전에 NAS에 오늘 데이터가 이미 있는지 확인
    if check_today_data_exists_on_nas():
        print("--- 프로세스 종료 ---")
        raise SystemExit(0)

    # 2. 다운로드 (로컬 존재 확인 및 재시도 포함)
    path, dt = download_agps()

    # 3. NAS 업로드 (계층 폴더 생성 및 인증 포함)
    if path and dt:
        upload_to_nas(path, dt)
    
    print("--- 프로세스 종료 ---")