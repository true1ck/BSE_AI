"""
Setup script for BSE Announcements Extractor & Insights Platform
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is 3.8+"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True

def check_postgresql():
    """Check if PostgreSQL is available"""
    try:
        result = subprocess.run(['psql', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ PostgreSQL detected: {result.stdout.strip()}")
            return True
    except FileNotFoundError:
        pass
    
    print("❌ PostgreSQL not found. Please install PostgreSQL 12+")
    return False

def create_virtual_environment():
    """Create virtual environment"""
    venv_path = Path("venv")
    
    if venv_path.exists():
        print("✅ Virtual environment already exists")
        return True
    
    try:
        subprocess.run([sys.executable, '-m', 'venv', 'venv'], check=True)
        print("✅ Virtual environment created")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to create virtual environment")
        return False

def install_dependencies():
    """Install Python dependencies"""
    venv_python = get_venv_python()
    
    try:
        subprocess.run([venv_python, '-m', 'pip', 'install', '--upgrade', 'pip'], check=True)
        subprocess.run([venv_python, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
        print("✅ Dependencies installed")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies")
        return False

def get_venv_python():
    """Get path to Python executable in virtual environment"""
    if sys.platform == "win32":
        return Path("venv") / "Scripts" / "python.exe"
    else:
        return Path("venv") / "bin" / "python"

def create_database():
    """Create PostgreSQL database"""
    try:
        # Check if database exists
        result = subprocess.run([
            'psql', '-U', 'postgres', '-lqt'
        ], capture_output=True, text=True)
        
        if 'bse_announcements' in result.stdout:
            print("✅ Database 'bse_announcements' already exists")
            return True
        
        # Create database
        subprocess.run([
            'createdb', '-U', 'postgres', 'bse_announcements'
        ], check=True)
        print("✅ Database 'bse_announcements' created")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to create database: {e}")
        print("Please create the database manually: createdb -U postgres bse_announcements")
        return False

def initialize_schema():
    """Initialize database schema"""
    schema_file = Path("src/bse_extractor/database/schema.sql")
    
    if not schema_file.exists():
        print("❌ Schema file not found")
        return False
    
    try:
        subprocess.run([
            'psql', '-U', 'postgres', '-d', 'bse_announcements', '-f', str(schema_file)
        ], check=True)
        print("✅ Database schema initialized")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to initialize schema: {e}")
        return False

def set_environment_variables():
    """Guide user to set environment variables"""
    print("\n📋 Environment Variables Setup:")
    print("You need to set the following environment variables:")
    print("")
    
    if sys.platform == "win32":
        print("Windows:")
        print("set DB_PASSWORD=your_postgresql_password")
    else:
        print("Linux/Mac:")
        print("export DB_PASSWORD=your_postgresql_password")
    
    print("\nAlternatively, you can create a .env file in the project root:")
    print("DB_PASSWORD=your_postgresql_password")
    
    return True

def verify_setup():
    """Verify the setup"""
    print("\n🔍 Verifying setup...")
    
    # Check if all components exist
    checks = [
        (Path("config/settings.yaml").exists(), "Configuration file"),
        (Path("src/bse_extractor/main.py").exists(), "Main application"),
        (Path("venv").exists(), "Virtual environment"),
        (Path("requirements.txt").exists(), "Requirements file"),
    ]
    
    all_good = True
    for check, name in checks:
        if check:
            print(f"✅ {name} found")
        else:
            print(f"❌ {name} missing")
            all_good = False
    
    return all_good

def main():
    """Main setup function"""
    print("🚀 BSE Announcements Extractor Setup")
    print("=" * 40)
    
    # Check prerequisites
    if not check_python_version():
        return 1
    
    if not check_postgresql():
        print("\nPlease install PostgreSQL and try again.")
        return 1
    
    # Setup steps
    steps = [
        ("Creating virtual environment", create_virtual_environment),
        ("Installing dependencies", install_dependencies),
        ("Creating database", create_database),
        ("Initializing schema", initialize_schema),
        ("Setting up environment variables", set_environment_variables),
        ("Verifying setup", verify_setup),
    ]
    
    for step_name, step_func in steps:
        print(f"\n📦 {step_name}...")
        if not step_func():
            print(f"❌ Setup failed at: {step_name}")
            return 1
    
    print("\n" + "=" * 50)
    print("🎉 Setup completed successfully!")
    print("\nNext steps:")
    print("1. Set your database password: export DB_PASSWORD='your_password'")
    print("2. Activate virtual environment:")
    
    if sys.platform == "win32":
        print("   venv\\Scripts\\activate")
    else:
        print("   source venv/bin/activate")
    
    print("3. Run the application:")
    print("   python run.py")
    print("   OR")
    print("   python src/bse_extractor/main.py")
    
    print("\nFor more information, see README.md")
    print("=" * 50)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
