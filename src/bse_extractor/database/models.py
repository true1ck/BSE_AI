"""
SQLAlchemy models for BSE Announcements database
"""

from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, Date, ForeignKey, DECIMAL, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()


class Company(Base):
    """Company information table"""
    __tablename__ = 'companies'
    
    company_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    bse_code = Column(String(20), unique=True, nullable=False, index=True)
    sector = Column(String(100))
    industry = Column(String(100))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    announcements = relationship("Announcement", back_populates="company")
    
    def __repr__(self):
        return f"<Company(id={self.company_id}, name='{self.name}', bse_code='{self.bse_code}')>"


class Announcement(Base):
    """Announcements table"""
    __tablename__ = 'announcements'
    
    announcement_id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey('companies.company_id'), index=True)
    bse_announcement_id = Column(String(50), unique=True)  # BSE internal ID for deduplication
    announcement_type = Column(String(100))
    category = Column(String(100), index=True)
    subcategory = Column(String(100), index=True)
    headline = Column(Text)
    full_text = Column(Text)
    pdf_url = Column(String(500))
    pdf_local_path = Column(String(500))
    xbrl_url = Column(String(500))
    exchange_received_time = Column(DateTime)
    exchange_disseminated_time = Column(DateTime)
    announcement_date = Column(Date, index=True)
    impact_score = Column(Float, default=0.0)
    processed_flag = Column(Boolean, default=False, index=True)
    file_size_bytes = Column(BigInteger)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    company = relationship("Company", back_populates="announcements")
    entities = relationship("Entity", back_populates="announcement")
    audit_logs = relationship("AuditLog", back_populates="announcement")
    
    def __repr__(self):
        return f"<Announcement(id={self.announcement_id}, company_id={self.company_id}, headline='{self.headline[:50]}...')>"


class Entity(Base):
    """Entities extracted from announcements"""
    __tablename__ = 'entities'
    
    entity_id = Column(Integer, primary_key=True, autoincrement=True)
    announcement_id = Column(Integer, ForeignKey('announcements.announcement_id'), index=True)
    entity_type = Column(String(50), index=True)  # Material, Supplier, Partner, Customer, etc.
    name = Column(String(255))
    quantity = Column(String(50))
    value_amount = Column(DECIMAL(15, 2))
    currency = Column(String(10))
    confidence_score = Column(Float, default=0.0)
    extraction_method = Column(String(50))  # NLP, Manual, etc.
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    announcement = relationship("Announcement", back_populates="entities")
    
    def __repr__(self):
        return f"<Entity(id={self.entity_id}, type='{self.entity_type}', name='{self.name}')>"


class AuditLog(Base):
    """Audit logs for tracking processing status"""
    __tablename__ = 'audit_logs'
    
    log_id = Column(Integer, primary_key=True, autoincrement=True)
    announcement_id = Column(Integer, ForeignKey('announcements.announcement_id'), index=True)
    status = Column(String(50), index=True)  # Scraped, PDF_Downloaded, NLP_Processed, Indexed
    message = Column(Text)
    error_details = Column(Text)
    processing_time_seconds = Column(Float)
    created_at = Column(DateTime, default=func.now(), index=True)
    
    # Relationships
    announcement = relationship("Announcement", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog(id={self.log_id}, announcement_id={self.announcement_id}, status='{self.status}')>"


# Utility classes for data transfer
class AnnouncementData:
    """Data class for announcement information from BSE API"""
    
    def __init__(self, **kwargs):
        self.SCRIP_CD = kwargs.get('SCRIP_CD', '')
        self.COMPANY_NAME = kwargs.get('COMPANY_NAME', '')
        self.EX_DATE = kwargs.get('EX_DATE', '')
        self.SUBJECT = kwargs.get('SUBJECT', '')
        self.CATEGORY = kwargs.get('CATEGORY', '')
        self.SUB_CATEGORY = kwargs.get('SUB_CATEGORY', '')
        self.ATTACHMENTNAME = kwargs.get('ATTACHMENTNAME', '')
        self.PDF_FILE_NAME = kwargs.get('PDF_FILE_NAME', '')
        self.DISSEMINATION_DATE = kwargs.get('DISSEMINATION_DATE', '')
        self.NEWSID = kwargs.get('NEWSID', '')
        self.MORE = kwargs.get('MORE', '')
        
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'scrip_code': self.SCRIP_CD,
            'company_name': self.COMPANY_NAME,
            'ex_date': self.EX_DATE,
            'subject': self.SUBJECT,
            'category': self.CATEGORY,
            'sub_category': self.SUB_CATEGORY,
            'attachment_name': self.ATTACHMENTNAME,
            'pdf_file_name': self.PDF_FILE_NAME,
            'dissemination_date': self.DISSEMINATION_DATE,
            'news_id': self.NEWSID,
            'more': self.MORE
        }
    
    def __repr__(self):
        return f"<AnnouncementData(company='{self.COMPANY_NAME}', subject='{self.SUBJECT[:50]}...')>"
