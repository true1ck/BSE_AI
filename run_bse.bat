@echo off
echo 🚀 BSE Announcements Platform
echo ===========================

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Set environment
set DB_PASSWORD=ck
set PATH=%PATH%;C:\Program Files\PostgreSQL\17\bin

REM Run the platform
python run.py %*

echo.
echo ✅ BSE Platform execution completed
pause
