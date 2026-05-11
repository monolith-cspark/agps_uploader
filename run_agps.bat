@echo off
setlocal

REM 배치 파일 위치로 작업 디렉터리 이동
cd /d "%~dp0"

REM Python 스크립트 실행
python main.py

if errorlevel 1 (
    echo.
    echo [ERROR] main.py 실행 중 오류가 발생했습니다.
    exit /b %errorlevel%
)

echo.
echo [OK] main.py 실행이 완료되었습니다.
endlocal
