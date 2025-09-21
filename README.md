# BSE Announcements Extractor & Insights Platform

A comprehensive Python-based system for extracting, processing, and analyzing BSE (Bombay Stock Exchange) corporate announcements. The platform automatically downloads PDFs, organizes them in a structured folder hierarchy, and provides insights into corporate activities.

## 🚀 Features

- **Parallel Data Extraction**: High-speed extraction using concurrent processing with up to 16 workers
- **Intelligent PDF Management**: Automated download and organization with enhanced company name extraction
- **Smart Categorization**: AI-powered classification of announcements into tiers (🏆 Gold, 🥈 Silver, 🥉 Bronze)
- **Database Integration**: PostgreSQL database with comprehensive audit logging
- **Enhanced Impact Scoring**: Advanced scoring system for announcement importance
- **Structured Storage**: Hierarchical folder organization for easy navigation
- **Data Management Tools**: Comprehensive tools for clearing, resetting, and managing data
- **Unlimited Downloads**: No artificial limits on PDF downloads
- **Real-time Progress**: Live progress tracking and detailed logging

## 📋 Table of Contents

- [Installation](#installation)
- [Database Setup](#database-setup)
- [Configuration](#configuration)
- [Usage](#usage)
- [Command Line Options](#command-line-options)
- [Data Management](#data-management)
- [Folder Structure](#folder-structure)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

## 📁 Project Structure

```
BSE_AI/
├── src/bse_extractor/           # Main application code
│   ├── database/                # Database models and connections
│   │   ├── models.py           # SQLAlchemy models
│   │   ├── connection.py       # Database connection management
│   │   └── schema.sql          # Database schema
│   ├── scrapers/               # Web scraping modules
│   │   └── bse_scraper.py      # BSE API scraper
│   ├── storage/                # PDF storage management
│   │   └── pdf_manager.py      # PDF download and organization
│   ├── utils/                  # Utility modules
│   │   ├── config_manager.py   # Configuration management
│   │   ├── logger.py           # Logging utilities
│   │   ├── category_manager.py # Category classification
│   │   └── enhanced_impact_scorer.py # Impact scoring
│   └── main.py                 # Main orchestrator
├── config/                     # Configuration files
│   └── config.yaml             # Main configuration
├── storage/pdfs/               # PDF storage (organized hierarchically)
├── logs/                       # Application logs
├── temp/                       # Temporary files
├── cache/                      # Cache files
├── requirements.txt            # Python dependencies
├── run.py                      # Main entry point
├── clear_data.py              # Data management tool
└── README.md                   # This file
```

## 🛠 Installation

### Prerequisites

- Python 3.8 or higher
- PostgreSQL 12 or higher
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/bse-announcements-extractor.git
cd bse-announcements-extractor
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Additional Requirements (if needed)

```bash
pip install psycopg2-binary requests beautifulsoup4 sqlalchemy pandas numpy scikit-learn
```

## 🗄 Database Setup

### 1. Install PostgreSQL

Download and install PostgreSQL from [official website](https://www.postgresql.org/download/).

### 2. Create Database

```sql
-- Connect to PostgreSQL as superuser
CREATE DATABASE bse_announcements;
CREATE USER bse_user WITH ENCRYPTED PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE bse_announcements TO bse_user;
```

### 3. Configure Database Connection

Update the database configuration in `config/config.yaml`:

```yaml
database:
  host: localhost
  port: 5432
  name: bse_announcements
  user: bse_user
  password: your_password
```

## ⚙️ Configuration

### Main Configuration File: `config/config.yaml`

```yaml
# Database Configuration
database:
  host: localhost
  port: 5432
  name: bse_announcements
  user: bse_user
  password: your_password
  pool_size: 10
  max_overflow: 20

# Storage Configuration
storage:
  base_dir: storage
  pdfs_dir: storage/pdfs
  organize_by_category: true
  folder_structure:
    - category      # BSE Category (e.g., "Company Update")
    - tier         # Tier classification (🏆_GOLD_TIER, 🥈_SILVER_TIER, 🥉_BRONZE_TIER)
    - category_group # Category group (e.g., "Contracts_and_Orders")
    - subcategory   # Subcategory (e.g., "Award_of_Order_Receipt_of_Order")
    - company      # Company name
  max_file_size_mb: 100

# Logging Configuration
logging:
  level: INFO
  file: logs/bse_extractor.log
  console: true
  max_size_mb: 50
  backup_count: 5

# Scraping Configuration
scraping:
  max_retries: 3
  retry_delay: 1
  timeout: 30
  user_agent: "BSE Extractor Bot 1.0"
```

## 🖥️ Usage

### Basic Usage

Extract announcements for the last 7 days:
```bash
python run.py
```

### Extract Specific Date Range

```bash
python run.py --start-date 2025-09-14 --end-date 2025-09-21
```

### Extract with Custom Workers

```bash
python run.py --max-workers 12 --start-date 2025-09-14 --end-date 2025-09-21
```

### Extract Only (No PDF Downloads)

```bash
python run.py --extract-only --start-date 2025-09-14 --end-date 2025-09-21
```

### Force Download All PDFs

```bash
python run.py --force-download-all --start-date 2025-09-14 --end-date 2025-09-21
```

## 📝 Command Line Options

| Option | Description | Default |
|--------|-------------|---------||
| `--config` | Path to configuration file | `config/config.yaml` |
| `--start-date` | Start date (YYYY-MM-DD) | 7 days ago |
| `--end-date` | End date (YYYY-MM-DD) | Today |
| `--download-limit` | Limit number of PDFs to download | Unlimited |
| `--extract-only` | Only extract announcements, don't download PDFs | False |
| `--no-parallel` | Disable parallel fetching | False |
| `--max-workers` | Maximum parallel workers | 8 |
| `--force-download-all` | Force download all PDFs in date range | False |

## 🗂 Data Management

### Clear Data Script

The system includes a comprehensive data management tool:

```bash
# Show current data summary
python clear_data.py --summary

# Clear only database
python clear_data.py --clear-database

# Clear only PDFs
python clear_data.py --clear-pdfs

# Clear only logs
python clear_data.py --clear-logs

# Clear only temporary/cache files
python clear_data.py --clear-temp

# Clear all data files (PDFs, logs, cache)
python clear_data.py --clear-all-files

# Complete reset (database + all files)
python clear_data.py --complete-reset
```

### Data Management Options

| Command | Description |
|---------|-------------|
| `--summary` | Show current database and file statistics |
| `--clear-database` | Clear all database tables |
| `--clear-pdfs` | Delete all downloaded PDF files |
| `--clear-logs` | Delete all log files |
| `--clear-temp` | Clear temporary and cache files |
| `--clear-data` | Delete processed data files |
| `--clear-all-files` | Clear all local files (PDFs, logs, cache, data) |
| `--complete-reset` | Complete system reset (database + all files) |

## 📁 Folder Structure

The system organizes PDFs in a hierarchical structure:

```
storage/
├── pdfs/
│   └── Company_Update/           # BSE Category
│       ├── 🏆_GOLD_TIER/        # High-impact announcements
│       │   ├── Contracts_and_Orders/
│       │   │   └── Award_of_Order_Receipt_of_Order/
│       │   │       └── Company_Name/
│       │   │           └── ORDER_2025-09-21_Company_Name_abc123.pdf
│       │   ├── Mergers_Acquisitions_Restructuring/
│       │   │   ├── Acquisition/
│       │   │   ├── Scheme_of_Arrangement/
│       │   │   └── Joint_Venture/
│       │   └── Updates_and_Announcements/
│       │       ├── Press_Release_Media_Release/
│       │       └── Credit_Rating/
│       ├── 🥈_SILVER_TIER/       # Medium-impact announcements
│       │   └── Strategic_Direction_Planning/
│       │       └── Change_in_Management_Control/
│       └── 🥉_BRONZE_TIER/       # Lower-impact announcements
├── logs/                         # System logs
├── temp/                         # Temporary files
└── cache/                        # Cache files
```

## 📈 Examples

### Example 1: Daily Extraction

```bash
# Extract today's announcements
python run.py --start-date 2025-09-21 --end-date 2025-09-21
```

### Example 2: Weekly Report

```bash
# Extract last week's data with high parallelism
python run.py --start-date 2025-09-14 --end-date 2025-09-21 --max-workers 16
```

### Example 3: Limited Download

```bash
# Extract all but limit PDF downloads to 100
python run.py --download-limit 100 --start-date 2025-09-14 --end-date 2025-09-21
```

### Example 4: Data Reset and Fresh Start

```bash
# Complete system reset
python clear_data.py --complete-reset

# Fresh extraction for the last 7 days
python run.py --max-workers 8
```

## 🔧 Troubleshooting

### Common Issues

#### 1. Database Connection Error
```bash
Error: could not connect to server
```
**Solution**: Ensure PostgreSQL is running and credentials are correct in `config/config.yaml`.

#### 2. Permission Error on PDF Download
```bash
PermissionError: [Errno 13] Permission denied
```
**Solution**: Ensure the `storage` directory has write permissions.

#### 3. Memory Error with Large Datasets
```bash
MemoryError: Unable to allocate memory
```
**Solution**: Reduce `--max-workers` or use `--download-limit` to process in smaller batches.

#### 4. SSL Certificate Error
```bash
SSLCertVerificationError
```
**Solution**: Check internet connection and firewall settings.

### Performance Optimization

- **Parallel Workers**: Adjust `--max-workers` based on your system (recommended: 8-16)
- **Batch Processing**: Use `--download-limit` for large datasets
- **Database Tuning**: Increase `pool_size` in config for high concurrency

### Logging

Check logs for detailed information:
```bash
# View recent logs
tail -f logs/bse_extractor.log

# Search for errors
grep -i error logs/bse_extractor.log
```

## 📈 System Requirements

### Minimum Requirements
- **CPU**: 2 cores, 2.0 GHz
- **RAM**: 4 GB
- **Storage**: 10 GB free space
- **Network**: Broadband internet connection

### Recommended Requirements
- **CPU**: 4+ cores, 3.0+ GHz
- **RAM**: 8+ GB
- **Storage**: 50+ GB SSD
- **Network**: High-speed broadband

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- BSE (Bombay Stock Exchange) for providing the data API
- PostgreSQL community for the excellent database system
- Python community for the amazing libraries

## 📞 Support

For support, questions, or contributions, please:
1. Check the [Issues](https://github.com/your-username/bse-announcements-extractor/issues) section
2. Create a new issue with detailed description
3. Include system information and error logs

---

**Happy Extracting! 🚀**

