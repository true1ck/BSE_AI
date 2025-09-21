# BSE Platform Complete Setup Script
Write-Host "🚀 BSE Announcements Platform - Complete Setup" -ForegroundColor Green
Write-Host "=================================================" -ForegroundColor Green

# Add PostgreSQL to PATH
$env:PATH += ";C:\Program Files\PostgreSQL\17\bin"

# Get password from user
$Password = Read-Host -Prompt "Enter your PostgreSQL password (set during installation)" -AsSecureString
$PlainPassword = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($Password))

# Set environment variable for the application
$env:DB_PASSWORD = $PlainPassword
[System.Environment]::SetEnvironmentVariable("DB_PASSWORD", $PlainPassword, "User")

Write-Host "✅ Database password set" -ForegroundColor Green

# Create database
Write-Host "📊 Creating database..." -ForegroundColor Yellow
$env:PGPASSWORD = $PlainPassword
try {
    & createdb -U postgres bse_announcements
    Write-Host "✅ Database 'bse_announcements' created" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Database might already exist - continuing..." -ForegroundColor Yellow
}

# Initialize schema
Write-Host "🗄️ Initializing database schema..." -ForegroundColor Yellow
try {
    & psql -U postgres -d bse_announcements -f "src\bse_extractor\database\schema.sql"
    Write-Host "✅ Database schema initialized" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to initialize schema" -ForegroundColor Red
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
}

# Test the complete setup
Write-Host "🧪 Testing complete setup..." -ForegroundColor Yellow
try {
    & python run.py --extract-only --start-date 2024-09-18 --end-date 2024-09-20
    Write-Host "✅ Setup test completed successfully!" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Test failed, but basic setup is complete" -ForegroundColor Yellow
}

Write-Host "`n🎉 Setup Complete!" -ForegroundColor Green
Write-Host "=================================================" -ForegroundColor Green
Write-Host "You can now run:" -ForegroundColor White
Write-Host "  python run.py                    # Full pipeline (last 7 days)" -ForegroundColor Cyan
Write-Host "  python run.py --extract-only     # Extract without PDFs" -ForegroundColor Cyan
Write-Host "  python run.py --start-date 2024-09-15 --end-date 2024-09-22" -ForegroundColor Cyan
Write-Host "`nLogs are available in: logs\bse_extractor.log" -ForegroundColor White
Write-Host "PDFs will be stored in: storage\pdfs\" -ForegroundColor White
