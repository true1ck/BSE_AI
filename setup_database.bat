@echo off
echo 🗄️ Setting up BSE Database
echo ========================

echo Step 1: Setting environment variable
set /p DB_PASSWORD=Enter your PostgreSQL password: 
setx DB_PASSWORD "%DB_PASSWORD%"

echo Step 2: Creating database
createdb -U postgres bse_announcements

echo Step 3: Initializing schema
psql -U postgres -d bse_announcements -f "src\bse_extractor\database\schema.sql"

echo ✅ Database setup complete!
echo You can now run: python run.py

pause
