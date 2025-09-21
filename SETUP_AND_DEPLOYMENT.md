# BSE Announcements Extractor - Setup and Deployment Guide

This guide provides comprehensive instructions for setting up and deploying the BSE Announcements Extractor & Insights Platform.

## 📋 Quick Setup Checklist

- [ ] Python 3.8+ installed
- [ ] PostgreSQL 12+ installed and running
- [ ] Git installed
- [ ] GitHub account ready
- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] Database configured
- [ ] Configuration file updated
- [ ] System tested

## 🚀 Step-by-Step Setup

### 1. System Requirements

**Minimum Requirements:**
- CPU: 2 cores, 2.0 GHz
- RAM: 4 GB
- Storage: 10 GB free space
- Network: Broadband internet

**Recommended:**
- CPU: 4+ cores, 3.0+ GHz
- RAM: 8+ GB
- Storage: 50+ GB SSD
- Network: High-speed broadband

### 2. Prerequisites Installation

#### Install Python 3.8+
```bash
# Windows: Download from python.org
# Ubuntu/Debian:
sudo apt update
sudo apt install python3.8 python3.8-venv python3.8-dev

# macOS:
brew install python@3.8
```

#### Install PostgreSQL 12+
```bash
# Windows: Download from postgresql.org
# Ubuntu/Debian:
sudo apt install postgresql postgresql-contrib

# macOS:
brew install postgresql
brew services start postgresql
```

#### Install Git
```bash
# Windows: Download from git-scm.com
# Ubuntu/Debian:
sudo apt install git

# macOS:
brew install git
```

### 3. Clone and Setup Repository

```bash
# Clone the repository
git clone https://github.com/your-username/bse-announcements-extractor.git
cd bse-announcements-extractor

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

### 4. Database Setup

#### Create Database and User
```sql
-- Connect to PostgreSQL as superuser
sudo -u postgres psql

-- Create database and user
CREATE DATABASE bse_announcements;
CREATE USER bse_user WITH ENCRYPTED PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE bse_announcements TO bse_user;

-- Grant additional permissions
GRANT CREATE ON SCHEMA public TO bse_user;
ALTER USER bse_user CREATEDB;

-- Exit PostgreSQL
\q
```

#### Test Database Connection
```bash
# Test connection
psql -h localhost -U bse_user -d bse_announcements -c "SELECT version();"
```

### 5. Configuration

#### Update Configuration File
Edit `config/config.yaml`:

```yaml
database:
  host: localhost
  port: 5432
  name: bse_announcements
  user: bse_user
  password: your_secure_password  # Use environment variable in production
  
logging:
  level: INFO
  file: logs/bse_extractor.log
  console: true

storage:
  base_dir: storage
  pdfs_dir: storage/pdfs
  organize_by_category: true
```

#### Create Environment File (Optional)
Create `.env` file for sensitive configuration:

```bash
# .env file
DB_PASSWORD=your_secure_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=bse_announcements
DB_USER=bse_user
```

### 6. Initial Testing

#### Test Basic Functionality
```bash
# Test configuration
python run.py --help

# Test database connection (without downloading)
python run.py --extract-only --start-date 2025-09-21 --end-date 2025-09-21

# Check data summary
python clear_data.py --summary
```

#### First Full Run
```bash
# Extract last 7 days with limited downloads for testing
python run.py --download-limit 10

# Check results
python clear_data.py --summary
```

### 7. Production Setup

#### Create Production Configuration
Create `config/production.yaml`:

```yaml
database:
  host: ${DB_HOST}
  port: ${DB_PORT}
  name: ${DB_NAME}
  user: ${DB_USER}
  password: ${DB_PASSWORD}
  pool_size: 20
  max_overflow: 40

logging:
  level: INFO
  file: /var/log/bse_extractor/bse_extractor.log
  console: false
  max_size_mb: 100
  backup_count: 10

storage:
  base_dir: /data/bse_storage
  pdfs_dir: /data/bse_storage/pdfs
  organize_by_category: true
```

#### Set up System Service (Linux)
Create `/etc/systemd/system/bse-extractor.service`:

```ini
[Unit]
Description=BSE Announcements Extractor
After=network.target postgresql.service

[Service]
Type=oneshot
User=bse-extractor
Group=bse-extractor
WorkingDirectory=/opt/bse-announcements-extractor
Environment=PYTHONPATH=/opt/bse-announcements-extractor
ExecStart=/opt/bse-announcements-extractor/venv/bin/python run.py --config config/production.yaml
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

#### Create Cron Job for Scheduled Runs
```bash
# Edit crontab
crontab -e

# Add daily extraction at 6 AM
0 6 * * * cd /opt/bse-announcements-extractor && /opt/bse-announcements-extractor/venv/bin/python run.py --config config/production.yaml

# Add weekly full extraction on Sundays at 2 AM
0 2 * * 0 cd /opt/bse-announcements-extractor && /opt/bse-announcements-extractor/venv/bin/python clear_data.py --complete-reset && /opt/bse-announcements-extractor/venv/bin/python run.py --start-date $(date -d '7 days ago' +%Y-%m-%d) --end-date $(date +%Y-%m-%d) --config config/production.yaml
```

## 🐙 GitHub Repository Setup

### 1. Create New Repository on GitHub

1. Go to https://github.com/new
2. Repository name: `bse-announcements-extractor`
3. Description: "BSE Announcements Extractor & Insights Platform - A comprehensive system for extracting and analyzing BSE corporate announcements"
4. Set to Public or Private as needed
5. **Don't** initialize with README (we already have one)
6. Click "Create repository"

### 2. Push Local Repository to GitHub

```bash
# Add GitHub remote
git remote add origin https://github.com/YOUR_USERNAME/bse-announcements-extractor.git

# Push to GitHub
git branch -M main
git push -u origin main
```

### 3. Set up GitHub Repository Features

#### Add Repository Topics
Go to your repository page and add topics:
- `bse`
- `stock-market`
- `data-extraction`
- `python`
- `postgresql`
- `pdf-processing`
- `financial-data`
- `automation`

#### Create GitHub Actions (Optional)
Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:13
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: test_bse_announcements
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v3
      with:
        python-version: '3.8'
        
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        
    - name: Run tests
      run: |
        pytest tests/
      env:
        DB_HOST: localhost
        DB_PORT: 5432
        DB_NAME: test_bse_announcements
        DB_USER: postgres
        DB_PASSWORD: postgres
```

## 🔧 Troubleshooting Common Issues

### Database Connection Issues

```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Restart PostgreSQL
sudo systemctl restart postgresql

# Check PostgreSQL logs
sudo tail -f /var/log/postgresql/postgresql-13-main.log
```

### Permission Issues
```bash
# Fix storage permissions
sudo chown -R $USER:$USER storage/
chmod -R 755 storage/

# Fix log permissions
sudo chown -R $USER:$USER logs/
chmod -R 755 logs/
```

### Memory Issues
```bash
# Reduce parallel workers
python run.py --max-workers 4

# Process in batches
python run.py --download-limit 100
```

### Network Issues
```bash
# Check connectivity to BSE
curl -I "https://www.bseindia.com"

# Check firewall settings
sudo ufw status
```

## 📊 Monitoring and Maintenance

### Log Monitoring
```bash
# Monitor real-time logs
tail -f logs/bse_extractor.log

# Search for errors
grep -i error logs/bse_extractor.log

# Check disk usage
df -h storage/
```

### Database Maintenance
```sql
-- Check database size
SELECT pg_size_pretty(pg_database_size('bse_announcements'));

-- Check table sizes
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Vacuum database
VACUUM ANALYZE;
```

### Performance Monitoring
```bash
# Check system resources
htop

# Monitor database connections
sudo -u postgres psql -c "SELECT * FROM pg_stat_activity WHERE datname = 'bse_announcements';"

# Check PDF storage usage
du -sh storage/pdfs/
```

## 🔄 Updates and Upgrades

### Updating the System
```bash
# Pull latest changes
git pull origin main

# Update dependencies
pip install -r requirements.txt --upgrade

# Run database migrations (if any)
# python migrate.py

# Test updated system
python run.py --extract-only --start-date $(date +%Y-%m-%d) --end-date $(date +%Y-%m-%d)
```

### Backup and Recovery
```bash
# Backup database
pg_dump -h localhost -U bse_user bse_announcements > backup_$(date +%Y%m%d).sql

# Backup configuration and data
tar -czf backup_$(date +%Y%m%d).tar.gz config/ storage/ logs/

# Restore database
psql -h localhost -U bse_user bse_announcements < backup_20250921.sql
```

## 📞 Support and Contributing

### Getting Help
1. Check the [troubleshooting section](#-troubleshooting-common-issues)
2. Review logs: `logs/bse_extractor.log`
3. Check [GitHub Issues](https://github.com/your-username/bse-announcements-extractor/issues)
4. Create a new issue with:
   - System information
   - Error logs
   - Steps to reproduce

### Contributing
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Add tests if applicable
5. Commit changes: `git commit -m 'Add amazing feature'`
6. Push to branch: `git push origin feature/amazing-feature`
7. Open a Pull Request

---

## 🎉 You're All Set!

Your BSE Announcements Extractor is now ready for production use. The system will:

✅ Extract BSE announcements automatically
✅ Download and organize PDFs in structured folders
✅ Store data in PostgreSQL with audit logging
✅ Provide comprehensive data management tools
✅ Scale to handle large datasets efficiently

**Next Steps:**
1. Set up automated daily runs
2. Configure monitoring alerts
3. Set up data backup procedures
4. Consider adding a web dashboard
5. Explore advanced features like NLP analysis

**Happy Extracting! 🚀**
