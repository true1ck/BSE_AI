#!/usr/bin/env python3
import sys
sys.path.insert(0, 'src')
from bse_extractor.utils.config_manager import load_config
from bse_extractor.database.connection import DatabaseManager
from bse_extractor.storage.pdf_manager import PDFDownloadManager

# Load config and initialize
config = load_config()
db_manager = DatabaseManager(config.to_dict())
pdf_manager = PDFDownloadManager(config.to_dict())

# Get a few announcements to test
with db_manager.get_session() as session:
    from bse_extractor.database.models import Announcement
    announcements = session.query(Announcement).limit(3).all()
    
    if announcements:
        print(f'Testing folder structure with {len(announcements)} announcements...')
        for ann in announcements:
            print(f'Category: {ann.category}')
            print(f'Subcategory: {ann.subcategory}')
            print(f'Company: {ann.company.name if ann.company else "Unknown"}')
            
            if ann.pdf_url:
                # Test path generation only
                from bse_extractor.database.models import AnnouncementData
                ann_data = AnnouncementData(
                    COMPANY_NAME=ann.company.name if ann.company else 'Unknown',
                    SUBJECT=ann.headline,
                    CATEGORY=ann.category,
                    SUB_CATEGORY=ann.subcategory,
                    EX_DATE='',
                    NEWSID=ann.bse_announcement_id,
                    ATTACHMENTNAME='test.pdf',
                    MORE=ann.full_text or ''
                )
                path = pdf_manager.get_storage_path(ann_data)
                print(f'New Storage path: {path}')
            print('-' * 70)
    else:
        print('No announcements found')
