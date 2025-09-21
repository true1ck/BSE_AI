@echo off
echo 🚀 Starting BSE Platform Web Interface...
echo.

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo 🔧 Activating virtual environment...
    call venv\Scripts\activate.bat
)

REM Set environment variables
set PGPASSWORD=ck
set FLASK_ENV=development
set FLASK_DEBUG=1

echo 📊 BSE Platform Web Interface
echo ============================
echo Dashboard:      http://localhost:5000
echo Announcements:  http://localhost:5000/announcements  
echo File Browser:   http://localhost:5000/files
echo Extract Data:   http://localhost:5000/extract
echo System Logs:    http://localhost:5000/logs
echo.
echo 🎯 Press Ctrl+C to stop the server
echo.

REM Start Flask app
python web_app.py

pause
