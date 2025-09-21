"""
Database connection and session management for BSE Announcements platform
"""

import os
import logging
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError
from typing import Generator, Optional
from datetime import date

from .models import Base, Company, Announcement, Entity, AuditLog

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Database connection and session management"""
    
    def __init__(self, config: dict):
        """Initialize database manager with configuration"""
        self.config = config
        self.engine = None
        self.SessionLocal = None
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize database connection"""
        try:
            # Build connection string
            db_config = self.config['database']
            password = os.getenv('DB_PASSWORD', db_config.get('password', ''))
            
            connection_string = (
                f"postgresql://{db_config['username']}:{password}@"
                f"{db_config['host']}:{db_config['port']}/{db_config['name']}"
            )
            
            # Create engine with connection pooling
            self.engine = create_engine(
                connection_string,
                poolclass=QueuePool,
                pool_size=db_config.get('pool_size', 10),
                max_overflow=db_config.get('max_overflow', 20),
                pool_pre_ping=True,  # Verify connections before use
                echo=False  # Set to True for SQL debugging
            )
            
            # Create session factory
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logger.info("Database connection initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database connection: {e}")
            raise
    
    def create_tables(self):
        """Create all tables if they don't exist"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created/verified successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise
    
    def execute_schema_file(self, schema_file_path: str):
        """Execute SQL schema file"""
        try:
            with open(schema_file_path, 'r', encoding='utf-8') as file:
                schema_sql = file.read()
            
            with self.engine.begin() as connection:
                # Split by semicolon and execute each statement
                statements = [stmt.strip() for stmt in schema_sql.split(';') if stmt.strip()]
                
                for statement in statements:
                    if statement:
                        connection.execute(text(statement))
            
            logger.info(f"Schema file {schema_file_path} executed successfully")
            
        except Exception as e:
            logger.error(f"Failed to execute schema file {schema_file_path}: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get database session with automatic cleanup"""
        if not self.SessionLocal:
            raise RuntimeError("Database not initialized")
        
        session = self.SessionLocal()
        try:
            yield session
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.get_session() as session:
                session.execute(text("SELECT 1"))
            logger.info("Database connection test successful")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def close(self):
        """Close database connections"""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connections closed")


class DatabaseService:
    """High-level database service operations"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def get_or_create_company(self, bse_code: str, company_name: str, 
                             sector: Optional[str] = None, 
                             industry: Optional[str] = None) -> int:
        """Get existing company or create new one, returns company ID"""
        with self.db_manager.get_session() as session:
            # Try to find existing company
            company = session.query(Company).filter(Company.bse_code == bse_code).first()
            
            if not company:
                # Create new company
                company = Company(
                    name=company_name,
                    bse_code=bse_code,
                    sector=sector,
                    industry=industry
                )
                session.add(company)
                session.commit()
                session.refresh(company)
                logger.info(f"Created new company: {company_name} ({bse_code})")
                return company.company_id
            else:
                # Update company name if different
                if company.name != company_name:
                    company.name = company_name
                    session.commit()
                    logger.info(f"Updated company name for {bse_code}: {company_name}")
                
                return company.company_id
    
    def create_announcement(self, announcement_data: dict) -> Optional[Announcement]:
        """Create new announcement"""
        try:
            with self.db_manager.get_session() as session:
                announcement = Announcement(**announcement_data)
                session.add(announcement)
                session.commit()
                session.refresh(announcement)
                return announcement
        except SQLAlchemyError as e:
            logger.error(f"Failed to create announcement: {e}")
            return None
    
    def announcement_exists(self, bse_announcement_id: str) -> bool:
        """Check if announcement already exists"""
        with self.db_manager.get_session() as session:
            return session.query(Announcement).filter(
                Announcement.bse_announcement_id == bse_announcement_id
            ).first() is not None
    
    def update_announcement_pdf_path(self, announcement_id: int, pdf_path: str, file_size: int):
        """Update announcement with PDF path and file size"""
        try:
            with self.db_manager.get_session() as session:
                announcement = session.query(Announcement).filter(
                    Announcement.announcement_id == announcement_id
                ).first()
                
                if announcement:
                    announcement.pdf_local_path = pdf_path
                    announcement.file_size_bytes = file_size
                    session.commit()
                    logger.info(f"Updated PDF path for announcement {announcement_id}")
        except SQLAlchemyError as e:
            logger.error(f"Failed to update PDF path for announcement {announcement_id}: {e}")
    
    def create_audit_log(self, announcement_id: int, status: str, 
                        message: str, error_details: Optional[str] = None,
                        processing_time: Optional[float] = None):
        """Create audit log entry"""
        try:
            with self.db_manager.get_session() as session:
                audit_log = AuditLog(
                    announcement_id=announcement_id,
                    status=status,
                    message=message,
                    error_details=error_details,
                    processing_time_seconds=processing_time
                )
                session.add(audit_log)
                session.commit()
        except SQLAlchemyError as e:
            logger.error(f"Failed to create audit log: {e}")
    
    def get_recent_announcements(self, days: int = 7, limit: int = 100):
        """Get recent announcements"""
        with self.db_manager.get_session() as session:
            return session.query(Announcement).join(Company).filter(
                Announcement.announcement_date >= text(f"CURRENT_DATE - INTERVAL '{days} days'")
            ).order_by(Announcement.announcement_date.desc()).limit(limit).all()
    
    def get_unprocessed_announcements(self, limit: int = 100):
        """Get unprocessed announcements"""
        with self.db_manager.get_session() as session:
            from sqlalchemy.orm import joinedload
            return session.query(Announcement).options(
                joinedload(Announcement.company)
            ).filter(
                Announcement.processed_flag == False
            ).limit(limit).all()
    
    def get_announcements_by_date_range(self, start_date: date, end_date: date, limit: int = 1000):
        """Get all announcements in date range regardless of processing status"""
        with self.db_manager.get_session() as session:
            from sqlalchemy.orm import joinedload
            return session.query(Announcement).options(
                joinedload(Announcement.company)
            ).filter(
                Announcement.announcement_date >= start_date,
                Announcement.announcement_date <= end_date,
                Announcement.pdf_url.isnot(None)  # Only get announcements with PDF URLs
            ).order_by(Announcement.announcement_date.desc()).limit(limit).all()
    
    def mark_announcement_processed(self, announcement_id: int):
        """Mark announcement as processed"""
        try:
            with self.db_manager.get_session() as session:
                announcement = session.query(Announcement).filter(
                    Announcement.announcement_id == announcement_id
                ).first()
                
                if announcement:
                    announcement.processed_flag = True
                    session.commit()
        except SQLAlchemyError as e:
            logger.error(f"Failed to mark announcement {announcement_id} as processed: {e}")
