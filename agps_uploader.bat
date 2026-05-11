@echo off
setlocal

REM agps_uploader — 배치 파일 위치로 작업 디렉터리 이동
cd /d "%~dp0"

python main.py

if errorlevel 1 (
    echo.
    echo [ERROR] agps_uploader(main.py) 실행 중 오류가 발생했습니다.
    exit /b %errorlevel%
)

echo.
echo [OK] agps_uploader 실행이 완료되었습니다.
endlocal
