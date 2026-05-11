# agps_uploader

u-blox AssistNow에서 AGPS 데이터를 받아 WebDAV(NAS)에 날짜별로 업로드하는 스크립트입니다.  
로컬에서는 `config.ini`를 쓰고, **GitHub Actions**에서는 저장소의 **Secrets / Variables**로 같은 값을 넣어 실행 시 `config.ini`가 자동 생성됩니다.

---

## 로컬에서 실행

1. `config.ini.example`을 복사해 `config.ini`로 저장합니다.
2. `[ASSISTNOW]`의 `URL`, `[NAS]`의 `BASE_URL`, `BASIC_AUTH` 등을 채웁니다.
3. `config.ini`는 `.gitignore`에 포함되어 **Git에 커밋되지 않습니다.**
4. Windows: `agps_uploader.bat` 실행 또는 `python main.py`

---

## GitHub Actions에서 실행할 때 설정 방법

저장소 **Settings → Secrets and variables → Actions**에서 입력합니다.

### 1. 반드시 Secrets에 넣을 것 (비밀번호·인증)

| 이름 | 설명 |
|------|------|
| `NAS_BASIC_AUTH` | WebDAV 업로드 계정. **`사용자이름:비밀번호`** 한 줄 문자열 (로컬 `config.ini`의 `[NAS]` → `BASIC_AUTH`와 동일 형식). |

- **Variables에는 넣지 마세요.** Variables 값은 저장소 권한이 있는 사람에게 GitHub 화면에서 그대로 보입니다.
- Secrets는 로그에 마스킹되며, 저장소에 평문으로 올라가지 않습니다.

### 2. Variables 또는 Secrets 중 하나에 넣으면 되는 것

워크플로는 **Variables가 있으면 Variables를 우선**하고, 비어 있으면 **같은 이름의 Secrets**를 사용합니다.

| 이름 | 설명 |
|------|------|
| `ASSISTNOW_URL` | AssistNow 전체 요청 URL (로컬 `config.ini`의 `[ASSISTNOW]` → `URL`과 동일). `chipcode` 등이 포함된 긴 주소입니다. |
| `NAS_BASE_URL` | WebDAV 베이스 URL (로컬 `config.ini`의 `[NAS]` → `BASE_URL`과 동일, 끝에 `/` 없어도 됨). |
| `VERIFY_SSL` | NAS HTTPS 인증서 검증 여부. `true` / `false` (비우면 동작상 `false`에 가깝게 처리). |

- URL만 바꾸고 싶을 때는 **Repository variables**에 두면 편합니다.
- AssistNow URL에 민감한 값이 섞여 있다면 **Secrets**에만 두어도 됩니다.

### 3. 입력 순서 요약

1. **Actions** 탭 → **Secrets and variables** → **Actions** 이동  
2. **Secrets** 탭  
   - `NAS_BASIC_AUTH` 추가 (필수)  
   - 필요 시 `ASSISTNOW_URL`, `NAS_BASE_URL`, `VERIFY_SSL`도 Secrets로만 관리 가능  
3. **Variables** 탭 (선택)  
   - `ASSISTNOW_URL`, `NAS_BASE_URL`, `VERIFY_SSL` 중 편한 것만 등록 (Secrets에 같은 이름이 없거나 비어 있을 때 사용)

### 4. 워크플로 동작

- `.github/workflows/agps_uploader.yml`이 실행될 때 위 값으로 **`config.ini`를 임시 생성**한 뒤 `python main.py`를 돌립니다.
- **매일 한국 시간 새벽 5시(KST)**에 한 번 실행되도록 cron이 잡혀 있습니다 (내부적으로 UTC 20:00).
- **Actions** 탭에서 해당 워크플로를 골라 **Run workflow**로 수동 실행도 가능합니다.

### 5. 주의사항

- **scheduled(cron) 워크플로는 저장소 기본 브랜치**에 워크플로 파일이 있어야 매일 돌아갑니다.
- Secrets/Variables **이름은 대소문자까지 위 표와 동일**해야 합니다.

---

## 필요한 파일

| 파일 | 역할 |
|------|------|
| `main.py` | 다운로드·NAS 업로드 로직 |
| `requirements.txt` | `requests`, `urllib3` |
| `config.ini.example` | 로컬용 설정 예시 |
| `.github/workflows/agps_uploader.yml` | GitHub Actions 정의 (`name: agps_uploader`) |
