@echo off
echo 🧪 Testing BSE Platform Components...
echo.

REM Test command line extraction
echo ⚡ Testing command line extraction...
python run.py --help
if %errorlevel% neq 0 (
    echo ❌ Command line interface failed
    pause
    exit /b 1
)

echo ✅ Command line interface working
echo.

REM Test web interface (just check if it starts)
echo 🌐 Testing web interface startup...
echo Note: Web interface runs at http://localhost:5000
echo Press Ctrl+C to stop the web server when done testing

python web_app.py
