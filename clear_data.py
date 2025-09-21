#!/usr/bin/env python3
"""
Improved script to clear announcements and related data from database
"""

import sys
import argparse
import shutil
from pathlib import Path
from datetime import date, datetime

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from bse_extractor.utils.config_manager import load_config
from bse_extractor.database.connection import DatabaseManager
from bse_extractor.database.models import Company, Announcement, Entity, AuditLog

def clear_log_files(config, confirm=True):
    """Clear all log files"""
    
    project_root = Path(__file__).parent
    logging_config = config.get('logging', {})
    log_file_path = logging_config.get('file_path', 'logs/bse_extractor.log')
    
    # Potential log locations
    log_locations = [
        project_root / 'logs',
        project_root / Path(log_file_path).parent,
        project_root  # Root directory log files
    ]
    
    log_files = []
    for location in log_locations:
        if location.exists():
            log_files.extend(list(location.rglob('*.log')))
    
    # Also check for rotated log files
    for location in log_locations:
        if location.exists():
            log_files.extend(list(location.rglob('*.log.*')))
    
    # Remove duplicates
    log_files = list(set(log_files))
    
    if not log_files:
        print("No log files found to delete")
        return
    
    total_size = sum(f.stat().st_size for f in log_files if f.exists())
    total_size_mb = total_size / (1024 * 1024)
    
    print(f"Found {len(log_files)} log files ({total_size_mb:.2f} MB) to delete")
    
    if confirm:
        response = input(f"Are you sure you want to delete {len(log_files)} log files? (yes/no): ")
        if response.lower() != 'yes':
            print("Log file deletion cancelled")
            return
    
    deleted_count = 0
    for log_file in log_files:
        try:
            if log_file.exists():
                log_file.unlink()
                deleted_count += 1
        except Exception as e:
            print(f"Error deleting {log_file}: {e}")
    
    print(f"Deleted {deleted_count} log files")

def clear_temp_and_cache_files(config, confirm=True):
    """Clear temporary and cache files"""
    
    project_root = Path(__file__).parent
    
    # Files and patterns to clear
    temp_patterns = [
        'reorganization_log.json',
        '*.tmp',
        '*.cache',
        '__pycache__',
        '.pytest_cache',
        '*.pyc',
        'temp_*',
        'cache_*'
    ]
    
    files_to_delete = []
    dirs_to_delete = []
    
    # Find files matching patterns
    for pattern in temp_patterns:
        if pattern.startswith('__') or pattern.startswith('.'):  # Directory patterns
            for item in project_root.rglob(pattern):
                if item.is_dir():
                    dirs_to_delete.append(item)
                else:
                    files_to_delete.append(item)
        else:
            files_to_delete.extend(list(project_root.rglob(pattern)))
    
    # Remove duplicates
    files_to_delete = list(set(files_to_delete))
    dirs_to_delete = list(set(dirs_to_delete))
    
    all_items = files_to_delete + dirs_to_delete
    
    if not all_items:
        print("No temporary/cache files found to delete")
        return
    
    # Calculate total size
    total_size = 0
    for item in files_to_delete:
        if item.exists() and item.is_file():
            total_size += item.stat().st_size
    
    for item in dirs_to_delete:
        if item.exists() and item.is_dir():
            for file_path in item.rglob('*'):
                if file_path.is_file():
                    try:
                        total_size += file_path.stat().st_size
                    except (OSError, PermissionError):
                        pass
    
    total_size_mb = total_size / (1024 * 1024)
    
    print(f"Found {len(files_to_delete)} temporary files and {len(dirs_to_delete)} cache directories ({total_size_mb:.2f} MB) to delete")
    
    if confirm:
        response = input(f"Are you sure you want to delete these temporary/cache files? (yes/no): ")
        if response.lower() != 'yes':
            print("Temporary file deletion cancelled")
            return
    
    # Delete files
    deleted_files = 0
    for file_path in files_to_delete:
        try:
            if file_path.exists() and file_path.is_file():
                file_path.unlink()
                deleted_files += 1
        except Exception as e:
            print(f"Error deleting file {file_path}: {e}")
    
    # Delete directories
    deleted_dirs = 0
    for dir_path in dirs_to_delete:
        try:
            if dir_path.exists() and dir_path.is_dir():
                shutil.rmtree(dir_path)
                deleted_dirs += 1
        except Exception as e:
            print(f"Error deleting directory {dir_path}: {e}")
    
    print(f"Deleted {deleted_files} temporary files and {deleted_dirs} cache directories")

def clear_processed_data_files(config, confirm=True):
    """Clear processed data files that are not source data"""
    
    project_root = Path(__file__).parent
    data_config = config.get('storage', {}).get('data_path', 'data')
    data_path = project_root / data_config
    
    if not data_path.exists():
        print(f"Data directory does not exist: {data_path}")
        return
    
    # Files to preserve (source/reference data)
    preserve_files = {
        'sample_announcements.json',
        'reference_data.json',
        'config_data.json'
    }
    
    # Find processed data files (exclude preserved files)
    data_files = []
    for file_path in data_path.rglob('*'):
        if file_path.is_file() and file_path.name not in preserve_files:
            # Skip if it looks like source/reference data
            if not any(keyword in file_path.name.lower() for keyword in ['sample', 'reference', 'template', 'config']):
                data_files.append(file_path)
    
    if not data_files:
        print("No processed data files found to delete")
        return
    
    total_size = sum(f.stat().st_size for f in data_files if f.exists())
    total_size_mb = total_size / (1024 * 1024)
    
    print(f"Found {len(data_files)} processed data files ({total_size_mb:.2f} MB) to delete")
    
    if confirm:
        print("Files to be deleted:")
        for f in data_files[:10]:  # Show first 10
            print(f"  - {f.name}")
        if len(data_files) > 10:
            print(f"  ... and {len(data_files) - 10} more files")
        
        response = input(f"Are you sure you want to delete these processed data files? (yes/no): ")
        if response.lower() != 'yes':
            print("Processed data file deletion cancelled")
            return
    
    deleted_count = 0
    for file_path in data_files:
        try:
            if file_path.exists():
                file_path.unlink()
                deleted_count += 1
        except Exception as e:
            print(f"Error deleting {file_path}: {e}")
    
    print(f"Deleted {deleted_count} processed data files")

def clear_pdf_files(config, confirm=True):
    """Clear all PDF files from storage"""
    
    storage_config = config.get('storage', {})
    pdf_base_path = Path(storage_config.get('pdf_base_path', 'storage/pdfs'))
    
    if not pdf_base_path.exists():
        print(f"PDF storage directory does not exist: {pdf_base_path}")
        return
    
    # Count files to delete
    pdf_files = list(pdf_base_path.rglob('*.pdf'))
    total_files = len(pdf_files)
    
    if total_files == 0:
        print("No PDF files found to delete")
        return
    
    # Calculate total size
    total_size = sum(f.stat().st_size for f in pdf_files if f.exists())
    total_size_mb = total_size / (1024 * 1024)
    
    print(f"Found {total_files} PDF files ({total_size_mb:.2f} MB) to delete")
    
    if confirm:
        response = input(f"Are you sure you want to delete {total_files} PDF files? (yes/no): ")
        if response.lower() != 'yes':
            print("File deletion cancelled")
            return
    
    # Delete all files
    deleted_count = 0
    for pdf_file in pdf_files:
        try:
            if pdf_file.exists():
                pdf_file.unlink()
                deleted_count += 1
        except Exception as e:
            print(f"Error deleting {pdf_file}: {e}")
    
    print(f"Deleted {deleted_count} PDF files")
    
    # Clean up empty directories
    cleanup_empty_directories(pdf_base_path)

def cleanup_empty_directories(base_path):
    """Remove empty directories recursively"""
    
    import os
    removed_count = 0
    
    # Walk the directory tree bottom-up to remove empty directories
    for root, dirs, files in os.walk(str(base_path), topdown=False):
        for dir_name in dirs:
            dir_path = Path(root) / dir_name
            try:
                if dir_path.exists() and not any(dir_path.iterdir()):
                    dir_path.rmdir()
                    removed_count += 1
            except OSError:
                # Directory not empty or other error
                pass
    
    if removed_count > 0:
        print(f"Cleaned up {removed_count} empty directories")

def clear_all_storage(config, confirm=True):
    """Clear entire storage directory"""
    
    storage_config = config.get('storage', {})
    pdf_base_path = Path(storage_config.get('pdf_base_path', 'storage/pdfs'))
    
    if not pdf_base_path.exists():
        print(f"Storage directory does not exist: {pdf_base_path}")
        return
    
    # Get directory size
    total_size = sum(
        f.stat().st_size for f in pdf_base_path.rglob('*') 
        if f.is_file()
    )
    total_size_mb = total_size / (1024 * 1024)
    file_count = len([f for f in pdf_base_path.rglob('*') if f.is_file()])
    
    print(f"Storage directory contains {file_count} files ({total_size_mb:.2f} MB)")
    
    if confirm:
        response = input(f"Are you sure you want to delete the entire storage directory? (yes/no): ")
        if response.lower() != 'yes':
            print("Storage deletion cancelled")
            return
    
    try:
        shutil.rmtree(pdf_base_path)
        print(f"Deleted entire storage directory: {pdf_base_path}")
        
        # Recreate the base directory
        pdf_base_path.mkdir(parents=True, exist_ok=True)
        print(f"Recreated empty storage directory: {pdf_base_path}")
        
    except Exception as e:
        print(f"Error deleting storage directory: {e}")

def show_storage_summary(config):
    """Show summary of files in storage"""
    
    storage_config = config.get('storage', {})
    pdf_base_path = Path(storage_config.get('pdf_base_path', 'storage/pdfs'))
    
    if not pdf_base_path.exists():
        print(f"Storage directory does not exist: {pdf_base_path}")
        return
    
    # Count files by type and calculate sizes
    pdf_files = list(pdf_base_path.rglob('*.pdf'))
    other_files = [f for f in pdf_base_path.rglob('*') if f.is_file() and not f.name.endswith('.pdf')]
    
    pdf_size = sum(f.stat().st_size for f in pdf_files if f.exists())
    other_size = sum(f.stat().st_size for f in other_files if f.exists())
    
    total_size = pdf_size + other_size
    
    print(f"\nStorage summary ({pdf_base_path}):")
    print(f"  PDF files: {len(pdf_files)} ({pdf_size / (1024 * 1024):.2f} MB)")
    print(f"  Other files: {len(other_files)} ({other_size / (1024 * 1024):.2f} MB)")
    print(f"  Total: {len(pdf_files) + len(other_files)} files ({total_size / (1024 * 1024):.2f} MB)")
    
    # Show directory structure
    if pdf_files or other_files:
        print(f"\nDirectory structure:")
        directories = set()
        for f in pdf_files + other_files:
            rel_path = f.relative_to(pdf_base_path)
            if rel_path.parent != Path('.'):
                directories.add(str(rel_path.parent))
        
        for directory in sorted(directories):
            dir_files = [f for f in pdf_files + other_files 
                        if str(f.relative_to(pdf_base_path).parent) == directory]
            print(f"  {directory}/: {len(dir_files)} files")

def show_all_file_summary(config):
    """Show summary of all local files that can be cleared"""
    
    project_root = Path(__file__).parent
    
    print("\n=== COMPLETE FILE SYSTEM SUMMARY ===")
    
    # Storage summary
    show_storage_summary(config)
    
    # Log files summary
    logging_config = config.get('logging', {})
    log_file_path = logging_config.get('file_path', 'logs/bse_extractor.log')
    log_locations = [
        project_root / 'logs',
        project_root / Path(log_file_path).parent,
        project_root
    ]
    
    log_files = []
    for location in log_locations:
        if location.exists():
            log_files.extend(list(location.rglob('*.log*')))
    
    log_files = list(set(log_files))
    log_size = sum(f.stat().st_size for f in log_files if f.exists()) / (1024 * 1024)
    
    print(f"\nLog files:")
    print(f"  Log files: {len(log_files)} ({log_size:.2f} MB)")
    
    # Temporary/cache files summary
    temp_patterns = ['reorganization_log.json', '*.tmp', '*.cache', '__pycache__', '.pytest_cache', '*.pyc']
    temp_files = []
    temp_dirs = []
    
    for pattern in temp_patterns:
        if pattern.startswith('__') or pattern.startswith('.'):
            for item in project_root.rglob(pattern):
                if item.is_dir():
                    temp_dirs.append(item)
                else:
                    temp_files.append(item)
        else:
            temp_files.extend(list(project_root.rglob(pattern)))
    
    temp_files = list(set(temp_files))
    temp_dirs = list(set(temp_dirs))
    
    temp_size = sum(f.stat().st_size for f in temp_files if f.exists() and f.is_file())
    for d in temp_dirs:
        if d.exists() and d.is_dir():
            for f in d.rglob('*'):
                if f.is_file():
                    try:
                        temp_size += f.stat().st_size
                    except (OSError, PermissionError):
                        pass
    
    temp_size_mb = temp_size / (1024 * 1024)
    
    print(f"\nTemporary/Cache files:")
    print(f"  Files: {len(temp_files)}, Directories: {len(temp_dirs)} ({temp_size_mb:.2f} MB)")
    
    # Data files summary
    data_path = project_root / config.get('storage', {}).get('data_path', 'data')
    data_files = []
    if data_path.exists():
        preserve_files = {'sample_announcements.json', 'reference_data.json', 'config_data.json'}
        for f in data_path.rglob('*'):
            if f.is_file() and f.name not in preserve_files:
                if not any(keyword in f.name.lower() for keyword in ['sample', 'reference', 'template', 'config']):
                    data_files.append(f)
    
    data_size = sum(f.stat().st_size for f in data_files if f.exists()) / (1024 * 1024)
    
    print(f"\nProcessed data files:")
    print(f"  Files: {len(data_files)} ({data_size:.2f} MB)")
    
    # Total summary
    total_files = len(log_files) + len(temp_files) + len(data_files)
    total_size = log_size + temp_size_mb + data_size
    
    print(f"\n=== TOTAL CLEARABLE FILES ===")
    print(f"Total files: {total_files} ({total_size:.2f} MB)")
    print(f"(This does not include storage/PDF files shown above)")

def clear_all_data(db_manager):
    """Clear all announcements and related data"""
    
    try:
        with db_manager.get_session() as session:
            print("Clearing all announcement data...")
            
            # Delete in the correct order due to foreign key constraints
            
            # 1. Delete entities (references announcements)
            entities_count = session.query(Entity).count()
            if entities_count > 0:
                session.query(Entity).delete()
                print(f"Deleted {entities_count} entities")
            
            # 2. Delete audit logs (references announcements)
            audit_logs_count = session.query(AuditLog).count()
            if audit_logs_count > 0:
                session.query(AuditLog).delete()
                print(f"Deleted {audit_logs_count} audit logs")
            
            # 3. Delete announcements
            announcements_count = session.query(Announcement).count()
            if announcements_count > 0:
                session.query(Announcement).delete()
                print(f"Deleted {announcements_count} announcements")
            
            # 4. Optionally delete companies (only if they have no other references)
            companies_count = session.query(Company).count()
            if companies_count > 0:
                session.query(Company).delete()
                print(f"Deleted {companies_count} companies")
            
            session.commit()
            print("All data cleared successfully!")
            
    except Exception as e:
        print(f"Error clearing data: {e}")
        raise

def clear_data_since_date(db_manager, since_date):
    """Clear announcements and related data since a specific date"""
    
    try:
        with db_manager.get_session() as session:
            print(f"Clearing announcement data since {since_date}...")
            
            # Get announcements to delete
            announcements_to_delete = session.query(Announcement).filter(
                Announcement.announcement_date >= since_date
            ).all()
            
            if not announcements_to_delete:
                print("No announcements found for the specified date range")
                return
            
            announcement_ids = [ann.announcement_id for ann in announcements_to_delete]
            print(f"Found {len(announcement_ids)} announcements to delete")
            
            # Delete in the correct order due to foreign key constraints
            
            # 1. Delete entities for these announcements
            entities_count = session.query(Entity).filter(
                Entity.announcement_id.in_(announcement_ids)
            ).delete(synchronize_session=False)
            if entities_count > 0:
                print(f"Deleted {entities_count} entities")
            
            # 2. Delete audit logs for these announcements
            audit_logs_count = session.query(AuditLog).filter(
                AuditLog.announcement_id.in_(announcement_ids)
            ).delete(synchronize_session=False)
            if audit_logs_count > 0:
                print(f"Deleted {audit_logs_count} audit logs")
            
            # 3. Delete the announcements themselves
            announcements_count = session.query(Announcement).filter(
                Announcement.announcement_id.in_(announcement_ids)
            ).delete(synchronize_session=False)
            print(f"Deleted {announcements_count} announcements")
            
            session.commit()
            print(f"Data cleared successfully for dates >= {since_date}!")
            
    except Exception as e:
        print(f"Error clearing data: {e}")
        raise

def show_data_summary(db_manager):
    """Show summary of current data in database"""
    
    try:
        with db_manager.get_session() as session:
            companies_count = session.query(Company).count()
            announcements_count = session.query(Announcement).count()
            entities_count = session.query(Entity).count()
            audit_logs_count = session.query(AuditLog).count()
            
            print("\nCurrent database summary:")
            print(f"  Companies: {companies_count}")
            print(f"  Announcements: {announcements_count}")
            print(f"  Entities: {entities_count}")
            print(f"  Audit logs: {audit_logs_count}")
            
            # Show some recent announcements
            recent_announcements = session.query(Announcement).order_by(
                Announcement.created_at.desc()
            ).limit(5).all()
            
            if recent_announcements:
                print("\nMost recent announcements:")
                for ann in recent_announcements:
                    print(f"  - {ann.announcement_id}: {ann.company.name if ann.company else 'Unknown'} - {ann.headline[:50] if ann.headline else 'No headline'}...")
                    print(f"    Date: {ann.announcement_date}, Created: {ann.created_at}")
            
    except Exception as e:
        print(f"Error showing summary: {e}")

def clear_all_local_files(config, confirm=True):
    """Clear all local files (PDFs, logs, temp/cache, processed data)"""
    
    if confirm:
        print("\nThis will clear ALL local files:")
        print("- All PDF files and storage")
        print("- All log files")
        print("- All temporary and cache files")
        print("- All processed data files (preserving reference data)")
        response = input("\nAre you sure you want to proceed? (yes/no): ")
        if response.lower() != 'yes':
            print("Local file clearing cancelled")
            return
    
    print("\n1. Clearing PDF files and storage...")
    clear_all_storage(config, confirm=False)
    
    print("\n2. Clearing log files...")
    clear_log_files(config, confirm=False)
    
    print("\n3. Clearing temporary and cache files...")
    clear_temp_and_cache_files(config, confirm=False)
    
    print("\n4. Clearing processed data files...")
    clear_processed_data_files(config, confirm=False)
    
    print("\nAll local files cleared successfully!")

def main():
    parser = argparse.ArgumentParser(description="Clear BSE announcements data and files")
    
    # Database operations
    parser.add_argument("--all", action="store_true", help="Clear all database data")
    parser.add_argument("--since", type=str, help="Clear database data since date (YYYY-MM-DD)")
    parser.add_argument("--summary", action="store_true", help="Show database summary only")
    
    # File operations
    parser.add_argument("--clear-files", action="store_true", help="Clear all PDF files from storage")
    parser.add_argument("--clear-storage", action="store_true", help="Clear entire storage directory")
    parser.add_argument("--clear-logs", action="store_true", help="Clear all log files")
    parser.add_argument("--clear-temp", action="store_true", help="Clear temporary and cache files")
    parser.add_argument("--clear-data", action="store_true", help="Clear processed data files")
    parser.add_argument("--clear-all-files", action="store_true", help="Clear ALL local files (storage, logs, temp, data)")
    parser.add_argument("--storage-summary", action="store_true", help="Show storage summary only")
    parser.add_argument("--files-summary", action="store_true", help="Show complete file system summary")
    
    # Combined operations
    parser.add_argument("--full-reset", action="store_true", help="Clear all database data AND all files")
    parser.add_argument("--complete-reset", action="store_true", help="Clear EVERYTHING (database + all local files)")
    
    # Configuration
    parser.add_argument("--config", type=str, help="Path to configuration file")
    
    args = parser.parse_args()
    
    # Check if at least one option is provided
    valid_options = [args.all, args.since, args.summary, args.clear_files, 
                    args.clear_storage, args.clear_logs, args.clear_temp, args.clear_data,
                    args.clear_all_files, args.storage_summary, args.files_summary, 
                    args.full_reset, args.complete_reset]
    
    if not any(valid_options):
        print("Please specify one of the available options")
        parser.print_help()
        return
    
    # Load configuration
    config = load_config(args.config)
    
    # Initialize database
    db_manager = DatabaseManager(config.to_dict())
    
    try:
        # Test connection
        if not db_manager.test_connection():
            print("Failed to connect to database")
            return
        
        # Handle different operations
        if args.summary:
            show_data_summary(db_manager)
        
        elif args.storage_summary:
            show_storage_summary(config.to_dict())
        
        elif args.files_summary:
            show_all_file_summary(config.to_dict())
        
        elif args.clear_logs:
            clear_log_files(config.to_dict())
        
        elif args.clear_temp:
            clear_temp_and_cache_files(config.to_dict())
        
        elif args.clear_data:
            clear_processed_data_files(config.to_dict())
        
        elif args.clear_all_files:
            clear_all_local_files(config.to_dict())
        
        elif args.clear_files:
            clear_pdf_files(config.to_dict())
        
        elif args.clear_storage:
            clear_all_storage(config.to_dict())
        
        elif args.full_reset:
            # Clear both database and files
            print("FULL RESET: This will clear ALL database data AND all files!")
            response = input("Are you sure you want to proceed? (yes/no): ")
            if response.lower() == 'yes':
                print("\n1. Clearing database data...")
                clear_all_data(db_manager)
                print("\n2. Clearing storage files...")
                clear_all_storage(config.to_dict(), confirm=False)
                print("\nFull reset completed!")
            else:
                print("Operation cancelled")
        
        elif args.complete_reset:
            # Clear EVERYTHING - database and all local files
            print("COMPLETE RESET: This will clear ALL database data AND all local files!")
            response = input("Are you sure you want to proceed? (yes/no): ")
            if response.lower() == 'yes':
                print("\n=== PHASE 1: Clearing database data ===")
                clear_all_data(db_manager)
                print("\n=== PHASE 2: Clearing all local files ===")
                clear_all_local_files(config.to_dict(), confirm=False)
                print("\n=== COMPLETE RESET FINISHED ===")
                print("All database data and local files have been cleared!")
            else:
                print("Operation cancelled")
        
        elif args.all:
            # Confirm before clearing all data
            response = input("Are you sure you want to clear ALL database data? (yes/no): ")
            if response.lower() == 'yes':
                clear_all_data(db_manager)
            else:
                print("Operation cancelled")
        
        elif args.since:
            try:
                since_date = datetime.strptime(args.since, "%Y-%m-%d").date()
                print(f"Clearing database data since {since_date}")
                clear_data_since_date(db_manager, since_date)
            except ValueError:
                print(f"Invalid date format: {args.since}. Use YYYY-MM-DD")
                return
        
        # Show summary after operations
        if args.all or args.since or args.full_reset or args.complete_reset:
            print("\n=== AFTER CLEARING SUMMARY ===")
            show_data_summary(db_manager)
            show_all_file_summary(config.to_dict())
        elif args.clear_files or args.clear_storage or args.clear_logs or args.clear_temp or args.clear_data or args.clear_all_files:
            print("\n=== AFTER CLEARING SUMMARY ===")
            show_all_file_summary(config.to_dict())
        
    except Exception as e:
        print(f"Fatal error: {e}")
        return 1
    
    finally:
        db_manager.close()

if __name__ == "__main__":
    main()
