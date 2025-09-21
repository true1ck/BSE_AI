#!/usr/bin/env python3
"""
Quick Clear Script for BSE Announcements System
Provides easy access to the most common clearing operations
"""

import subprocess
import sys
from pathlib import Path

def run_clear_command(args):
    """Run the clear_data.py script with given arguments"""
    clear_script = Path(__file__).parent / "clear_data.py"
    cmd = [sys.executable, str(clear_script)] + args
    
    try:
        result = subprocess.run(cmd, check=True, text=True, capture_output=True)
        print(result.stdout)
        if result.stderr:
            print("Errors:", result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {e}")
        print("stdout:", e.stdout)
        print("stderr:", e.stderr)
        return False

def main():
    print("=== BSE Announcements Quick Clear Menu ===")
    print()
    print("Choose an option:")
    print("1. Show summary (database + all files)")
    print("2. Clear database only (keep files)")
    print("3. Clear all local files only (keep database)")
    print("4. Clear temporary/cache files only")
    print("5. COMPLETE RESET (database + all files)")
    print("6. Show help menu")
    print("0. Exit")
    print()
    
    while True:
        try:
            choice = input("Enter your choice (0-6): ").strip()
            
            if choice == "0":
                print("Goodbye!")
                break
                
            elif choice == "1":
                print("\n=== SHOWING COMPLETE SUMMARY ===")
                run_clear_command(["--summary"])
                run_clear_command(["--files-summary"])
                
            elif choice == "2":
                print("\n=== CLEARING DATABASE ONLY ===")
                run_clear_command(["--all"])
                
            elif choice == "3":
                print("\n=== CLEARING ALL LOCAL FILES ===")
                run_clear_command(["--clear-all-files"])
                
            elif choice == "4":
                print("\n=== CLEARING TEMPORARY/CACHE FILES ===")
                run_clear_command(["--clear-temp"])
                
            elif choice == "5":
                print("\n=== COMPLETE RESET (DATABASE + ALL FILES) ===")
                run_clear_command(["--complete-reset"])
                
            elif choice == "6":
                print("\n=== HELP MENU ===")
                run_clear_command(["--help"])
                
            else:
                print("Invalid choice. Please enter a number between 0 and 6.")
                continue
                
            print("\n" + "="*50)
            print("Operation completed. Choose another option or press 0 to exit.")
            print()
            
        except KeyboardInterrupt:
            print("\nOperation cancelled by user.")
            break
        except Exception as e:
            print(f"Unexpected error: {e}")

if __name__ == "__main__":
    main()
