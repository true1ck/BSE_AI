#!/usr/bin/env python3
"""
Reorganize BSE PDFs into proper tier-based folder structure.

This script will move all PDFs from the current flat Company_Update structure
to the proper tier-based hierarchy based on subcategories and company names.
"""

import os
import sys
import json
import sqlite3
import logging
from pathlib import Path
from typing import Dict, Tuple, Optional, List
import shutil
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class PDFReorganizer:
    """Reorganizes PDFs into proper tier-based folder structure"""
    
    def __init__(self, base_path: str = "storage/pdfs"):
        self.base_path = Path(base_path)
        self.moves_log = []
        self.errors_log = []
        
        # Define tier and category mappings
        self.setup_category_mappings()
    
    def setup_category_mappings(self):
        """Setup category mappings for tier-based organization"""
        
        # GOLD TIER categories
        self.gold_tier_mapping = {
            # Contracts & Orders
            "Award of Order / Receipt of Order": ("🏆_GOLD_TIER", "Contracts_and_Orders", "Award_of_Order_Receipt_of_Order"),
            "Agreements, Contracts, Arrangements, MOU": ("🏆_GOLD_TIER", "Contracts_and_Orders", "Agreements_Contracts_Arrangements_MOU"),
            "Joint Venture": ("🏆_GOLD_TIER", "Contracts_and_Orders", "Joint_Venture"),
            
            # Mergers, Acquisitions & Restructuring
            "Acquisition": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "Acquisition"),
            "Amalgamation": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "Amalgamation"),
            "Merger": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "Merger"),
            "De-merger": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "De-merger"),
            "Scheme of Arrangement": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "Scheme_of_Arrangement"),
            "Slump Sale": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "Slump_Sale"),
            "Sale or disposal": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "Sale_or_disposal"),
            "Diversification / Disinvestment": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "Diversification_Disinvestment"),
            "Restructuring / Other Restructuring": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring", "Restructuring_Other_Restructuring"),
            
            # Updates & Announcements
            "Press Release / Media Release": ("🏆_GOLD_TIER", "Updates_and_Announcements", "Press_Release_Media_Release"),
            "Update-Acquisition/Scheme/Sale/Disposal/Reg30": ("🏆_GOLD_TIER", "Updates_and_Announcements", "Update-Acquisition_Scheme_Sale_Disposal_Reg30"),
        }
        
        # SILVER TIER categories
        self.silver_tier_mapping = {
            # Fundraising Activities
            "Raising of Funds": ("🥈_SILVER_TIER", "Fundraising_Activities", "Raising_of_Funds"),
            "Qualified Institutional Placement (QIP)": ("🥈_SILVER_TIER", "Fundraising_Activities", "Qualified_Institutional_Placement_(QIP)"),
            "Allotment of Equity Shares / Warrants": ("🥈_SILVER_TIER", "Fundraising_Activities", "Allotment_of_Equity_Shares_Warrants"),
            "Issue of Securities / Debt Securities / FCCBs": ("🥈_SILVER_TIER", "Fundraising_Activities", "Issue_of_Securities_Debt_Securities_FCCBs"),
            
            # Strategic Direction & Planning
            "Analyst / Investor Meet": ("🥈_SILVER_TIER", "Strategic_Direction_Planning", "Analyst_Investor_Meet"),
            "Investor Presentation / Earnings Call Transcript": ("🥈_SILVER_TIER", "Strategic_Direction_Planning", "Investor_Presentation_Earnings_Call_Transcript"),
            "Utilisation of Funds": ("🥈_SILVER_TIER", "Strategic_Direction_Planning", "Utilisation_of_Funds"),
            "Change in Management Control": ("🥈_SILVER_TIER", "Strategic_Direction_Planning", "Change_in_Management_Control"),
            
            # Credit & Financial Health
            "Credit Rating": ("🥈_SILVER_TIER", "Credit_Financial_Health", "Credit_Rating"),
        }
        
        # Combine mappings
        self.category_mapping = {**self.gold_tier_mapping, **self.silver_tier_mapping}
        
        # Prefix to category mapping (for files that are already categorized)
        self.prefix_to_category = {
            "ORDER": "Award of Order / Receipt of Order",
            "CONTRACT": "Agreements, Contracts, Arrangements, MOU",
            "JV": "Joint Venture",
            "ACQ": "Acquisition",
            "AMAL": "Amalgamation",
            "MERGER": "Merger",
            "DEMERGER": "De-merger",
            "SCHEME": "Scheme of Arrangement",
            "SLUMP": "Slump Sale",
            "DISPOSAL": "Sale or disposal",
            "DIVEST": "Diversification / Disinvestment",
            "RESTRUCT": "Restructuring / Other Restructuring",
            "PRESS": "Press Release / Media Release",
            "UPDATE": "Update-Acquisition/Scheme/Sale/Disposal/Reg30",
            "FUND": "Raising of Funds",
            "QIP": "Qualified Institutional Placement (QIP)",
            "ALLOT": "Allotment of Equity Shares / Warrants",
            "ISSUE": "Issue of Securities / Debt Securities / FCCBs",
            "MEET": "Analyst / Investor Meet",
            "PRESENT": "Investor Presentation / Earnings Call Transcript",
            "UTILIZE": "Utilisation of Funds",
            "MGMT": "Change in Management Control",
            "RATE": "Credit Rating",
            "GEN": "Press Release / Media Release"  # Default for generic files
        }
    
    def get_category_from_filename(self, filename: str) -> Optional[str]:
        """Determine category from filename prefix"""
        prefix = filename.split('_')[0]
        return self.prefix_to_category.get(prefix)
    
    def get_target_path(self, category: str, company_name: str) -> Tuple[Path, str]:
        """Get target path for a file based on category and company"""
        
        if category not in self.category_mapping:
            # Default to Press Release / Media Release for unknown categories
            category = "Press Release / Media Release"
        
        tier, category_group, subcategory = self.category_mapping[category]
        
        # Sanitize company name for folder
        sanitized_company = self.sanitize_folder_name(company_name)
        
        target_path = self.base_path / tier / category_group / subcategory / sanitized_company
        
        return target_path, subcategory
    
    def sanitize_folder_name(self, name: str) -> str:
        """Sanitize string for use as folder name"""
        if not name:
            return "Unknown_Company"
        
        # Remove or replace invalid characters
        invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
        sanitized = name
        
        for char in invalid_chars:
            sanitized = sanitized.replace(char, '_')
        
        # Replace multiple spaces with single underscore
        sanitized = ' '.join(sanitized.split())
        sanitized = sanitized.replace(' ', '_')
        
        # Remove multiple underscores
        while '__' in sanitized:
            sanitized = sanitized.replace('__', '_')
        
        # Remove leading/trailing underscores and dots
        sanitized = sanitized.strip('_.')
        
        # Limit length
        if len(sanitized) > 50:
            sanitized = sanitized[:47] + "..."
        
        return sanitized or "Unknown_Company"
    
    def update_filename_prefix(self, filename: str, new_category: str) -> str:
        """Update filename with correct prefix"""
        category_to_prefix = {v: k for k, v in self.prefix_to_category.items()}
        
        new_prefix = category_to_prefix.get(new_category, "GEN")
        
        # Split filename and replace prefix
        parts = filename.split('_')
        if len(parts) > 0:
            parts[0] = new_prefix
            return '_'.join(parts)
        
        return filename
    
    def find_all_pdfs(self) -> List[Tuple[Path, str, str]]:
        """Find all PDF files and extract company names"""
        pdfs = []
        
        for file_path in self.base_path.rglob('*.pdf'):
            if file_path.is_file():
                # Get company name from parent folder
                company_name = file_path.parent.name
                
                # Get category from filename or current folder structure
                category = self.get_category_from_filename(file_path.name)
                if not category:
                    # Try to infer from current location
                    if "Award_of_Order" in str(file_path):
                        category = "Award of Order / Receipt of Order"
                    elif "Agreements" in str(file_path):
                        category = "Agreements, Contracts, Arrangements, MOU"
                    elif "Joint_Venture" in str(file_path):
                        category = "Joint Venture"
                    else:
                        category = "Press Release / Media Release"  # Default
                
                pdfs.append((file_path, company_name, category))
        
        return pdfs
    
    def reorganize_pdfs(self, dry_run: bool = False) -> Dict:
        """Reorganize all PDFs into proper structure"""
        
        logger.info(f"Starting PDF reorganization (dry_run={dry_run})")
        
        # Find all PDF files
        pdf_files = self.find_all_pdfs()
        logger.info(f"Found {len(pdf_files)} PDF files to process")
        
        results = {
            "total_files": len(pdf_files),
            "moved": 0,
            "skipped": 0,
            "errors": 0,
            "dry_run": dry_run
        }
        
        for i, (current_path, company_name, category) in enumerate(pdf_files, 1):
            try:
                # Get target path
                target_dir, subcategory = self.get_target_path(category, company_name)
                
                # Update filename with correct prefix if needed
                new_filename = self.update_filename_prefix(current_path.name, category)
                target_path = target_dir / new_filename
                
                # Skip if already in correct location
                if current_path == target_path:
                    logger.debug(f"File already in correct location: {current_path}")
                    results["skipped"] += 1
                    continue
                
                # Log the planned move
                move_info = {
                    "from": str(current_path),
                    "to": str(target_path),
                    "company": company_name,
                    "category": category,
                    "subcategory": subcategory
                }
                
                if not dry_run:
                    # Create target directory
                    target_dir.mkdir(parents=True, exist_ok=True)
                    
                    # Move file
                    shutil.move(str(current_path), str(target_path))
                    logger.info(f"Moved [{i}/{len(pdf_files)}]: {current_path.name} -> {target_path}")
                else:
                    logger.info(f"Would move [{i}/{len(pdf_files)}]: {current_path} -> {target_path}")
                
                self.moves_log.append(move_info)
                results["moved"] += 1
                
                # Progress update
                if i % 50 == 0:
                    logger.info(f"Progress: {i}/{len(pdf_files)} files processed")
            
            except Exception as e:
                error_info = {
                    "file": str(current_path),
                    "error": str(e)
                }
                self.errors_log.append(error_info)
                logger.error(f"Error processing {current_path}: {e}")
                results["errors"] += 1
        
        # Clean up empty directories if not dry run
        if not dry_run:
            self.cleanup_empty_directories()
        
        logger.info(f"Reorganization complete: {results['moved']} moved, {results['skipped']} skipped, {results['errors']} errors")
        
        return results
    
    def cleanup_empty_directories(self):
        """Remove empty directories after reorganization"""
        removed_count = 0
        
        # Walk the directory tree bottom-up
        for root, dirs, files in os.walk(self.base_path, topdown=False):
            for dir_name in dirs:
                dir_path = Path(root) / dir_name
                try:
                    # Try to remove if empty
                    if dir_path.exists() and not any(dir_path.iterdir()):
                        dir_path.rmdir()
                        removed_count += 1
                        logger.debug(f"Removed empty directory: {dir_path}")
                except OSError:
                    # Directory not empty or other error
                    pass
        
        if removed_count > 0:
            logger.info(f"Cleaned up {removed_count} empty directories")
    
    def save_reorganization_log(self, results: Dict):
        """Save reorganization log to file"""
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "results": results,
            "moves": self.moves_log,
            "errors": self.errors_log
        }
        
        log_file = Path("reorganization_log.json")
        with open(log_file, 'w') as f:
            json.dump(log_data, f, indent=2)
        
        logger.info(f"Reorganization log saved to {log_file}")
    
    def verify_structure(self) -> Dict:
        """Verify the final folder structure matches requirements"""
        
        logger.info("Verifying folder structure...")
        
        verification = {
            "gold_tier": {"found": False, "categories": {}},
            "silver_tier": {"found": False, "categories": {}},
            "total_files": 0
        }
        
        # Check Gold Tier
        gold_path = self.base_path / "🏆_GOLD_TIER"
        if gold_path.exists():
            verification["gold_tier"]["found"] = True
            
            # Check expected categories
            expected_categories = [
                "Contracts_and_Orders",
                "Mergers_Acquisitions_Restructuring", 
                "Updates_and_Announcements"
            ]
            
            for category in expected_categories:
                cat_path = gold_path / category
                if cat_path.exists():
                    file_count = len(list(cat_path.rglob('*.pdf')))
                    verification["gold_tier"]["categories"][category] = file_count
        
        # Check Silver Tier
        silver_path = self.base_path / "🥈_SILVER_TIER"
        if silver_path.exists():
            verification["silver_tier"]["found"] = True
            
            # Check expected categories
            expected_categories = [
                "Fundraising_Activities",
                "Strategic_Direction_Planning",
                "Credit_Financial_Health"
            ]
            
            for category in expected_categories:
                cat_path = silver_path / category
                if cat_path.exists():
                    file_count = len(list(cat_path.rglob('*.pdf')))
                    verification["silver_tier"]["categories"][category] = file_count
        
        # Count total files
        verification["total_files"] = len(list(self.base_path.rglob('*.pdf')))
        
        logger.info(f"Verification complete. Total files: {verification['total_files']}")
        
        return verification


def main():
    """Main function"""
    
    print("🔄 BSE PDF Reorganization Tool")
    print("=" * 50)
    
    reorganizer = PDFReorganizer()
    
    # Ask user if they want to run in dry-run mode first
    response = input("Run in dry-run mode first to preview changes? (y/n): ").lower().strip()
    dry_run = response == 'y'
    
    try:
        # Run reorganization
        results = reorganizer.reorganize_pdfs(dry_run=dry_run)
        
        print(f"\n📊 Reorganization Results:")
        print(f"   Total files processed: {results['total_files']}")
        print(f"   Files moved: {results['moved']}")
        print(f"   Files skipped: {results['skipped']}")
        print(f"   Errors: {results['errors']}")
        print(f"   Dry run: {results['dry_run']}")
        
        if dry_run:
            print(f"\n⚠️  This was a dry run. No files were actually moved.")
            response = input("Proceed with actual reorganization? (y/n): ").lower().strip()
            if response == 'y':
                print(f"\n🚀 Running actual reorganization...")
                results = reorganizer.reorganize_pdfs(dry_run=False)
                print(f"✅ Reorganization completed successfully!")
        
        # Save log
        reorganizer.save_reorganization_log(results)
        
        # Verify structure
        print(f"\n🔍 Verifying final structure...")
        verification = reorganizer.verify_structure()
        
        print(f"\n🌟 Final Structure:")
        print(f"   🏆 Gold Tier: {'✅' if verification['gold_tier']['found'] else '❌'}")
        if verification["gold_tier"]["categories"]:
            for cat, count in verification["gold_tier"]["categories"].items():
                print(f"      {cat}: {count} files")
        
        print(f"   🥈 Silver Tier: {'✅' if verification['silver_tier']['found'] else '❌'}")
        if verification["silver_tier"]["categories"]:
            for cat, count in verification["silver_tier"]["categories"].items():
                print(f"      {cat}: {count} files")
        
        print(f"\n✨ Total files in organized structure: {verification['total_files']}")
        
    except Exception as e:
        logger.error(f"Error during reorganization: {e}")
        print(f"❌ Error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
