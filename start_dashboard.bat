@echo off
setlocal
title DSC Market - Dashboard
cd /d "%~dp0"

rem Open the existing server instead of starting a second instance.
powershell -NoProfile -Command "try { $r = Invoke-WebRequest 'http://127.0.0.1:8501/_stcore/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200 -and $r.Content.Trim() -eq 'ok') { exit 0 } } catch {}; exit 1" >nul 2>&1
if not errorlevel 1 (
    start "" "http://127.0.0.1:8501"
    exit /b 0
)

set "DASHBOARD_PYTHON=python"
if exist "D:\conda\python.exe" set "DASHBOARD_PYTHON=D:\conda\python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "DASHBOARD_PYTHON=%~dp0.venv\Scripts\python.exe"
"%DASHBOARD_PYTHON%" -c "import streamlit" >nul 2>&1
if errorlevel 1 (
    echo Khong tim thay Python co cai Streamlit.
    echo Hay kiem tra moi truong Python cua du an.
    pause
    exit /b 1
)

echo Dang khoi dong DSC Market...
echo Dashboard: http://127.0.0.1:8501
echo Giu cua so nay mo khi su dung. Nhan Ctrl+C de dung server.

rem Wait for a healthy server before opening the browser.
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for ($i = 0; $i -lt 60; $i++) { try { $r = Invoke-WebRequest 'http://127.0.0.1:8501/_stcore/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200 -and $r.Content.Trim() -eq 'ok') { Start-Process 'http://127.0.0.1:8501'; exit 0 } } catch {}; Start-Sleep -Seconds 1 }; exit 1" >nul 2>&1
"%DASHBOARD_PYTHON%" launch_dashboard.py
if errorlevel 1 (
    echo.
    echo Server chua khoi dong duoc. Xem thong bao loi ben tren.
    pause
    exit /b 1
)
endlocal
