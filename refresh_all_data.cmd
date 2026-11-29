@echo off
cd /d "%~dp0"
python download_all_history.py --refresh
if errorlevel 1 exit /b 1
python expanded_pipeline.py
if errorlevel 1 exit /b 1
python verify_expanded.py
if errorlevel 1 exit /b 1
python report_expanded.py
