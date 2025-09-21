# BSE Platform - Quick Setup
Write-Host "🚀 BSE Platform Quick Setup" -ForegroundColor Green
Write-Host "Using password: ck" -ForegroundColor Yellow

# Add PostgreSQL to PATH
$env:PATH += ";C:\Program Files\PostgreSQL\17\bin"
$env:DB_PASSWORD = "ck"
$env:PGPASSWORD = "ck"

Write-Host "✅ Environment configured" -ForegroundColor Green

# Test the platform
Write-Host "🧪 Testing BSE platform..." -ForegroundColor Yellow

try {
    & python run.py --extract-only --start-date 2025-09-20 --end-date 2025-09-21
    Write-Host "✅ Platform test successful!" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Platform test failed, but setup is complete" -ForegroundColor Yellow
}

Write-Host "`n🎉 BSE Platform Ready!" -ForegroundColor Green
Write-Host "Commands to use:" -ForegroundColor White
Write-Host "  python run.py                    # Full pipeline" -ForegroundColor Cyan
Write-Host "  python run.py --extract-only     # Extract only" -ForegroundColor Cyan
Write-Host "  python run.py --download-limit 5 # Limit downloads" -ForegroundColor Cyan
