@echo off
setlocal
title DSC Market - Update DNSE data
cd /d "%~dp0"
set "DASHBOARD_PYTHON=python"
if exist "D:\conda\python.exe" set "DASHBOARD_PYTHON=D:\conda\python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "DASHBOARD_PYTHON=%~dp0.venv\Scripts\python.exe"
echo Dang cap nhat phan nganh ICB tu API Vietcap...
"%DASHBOARD_PYTHON%" -X utf8 collect_stock_sectors.py
if errorlevel 1 echo Chua cap nhat duoc phan nganh. Tiep tuc dung danh muc da luu.
echo Dang tai du lieu thi truong DNSE. Vui long giu cua so nay mo.
"%DASHBOARD_PYTHON%" -X utf8 collect_market_snapshot.py
if errorlevel 2 (
    echo DNSE dang gioi han luot tai. Du lieu da nhan van duoc luu.
    echo Tai lai dashboard de xem. Hay cap nhat tiep khi han muc duoc mo lai.
    pause
    exit /b 2
)
if errorlevel 1 (
    echo Cap nhat chua thanh cong. Xem thong bao ben tren.
    pause
    exit /b 1
)
echo Da cap nhat. Nhan R hoac tai lai trang dashboard de doc du lieu moi.
pause
endlocal
