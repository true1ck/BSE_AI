-- BSE Announcements Extractor & Insights Platform Database Schema

-- Companies Table
CREATE TABLE IF NOT EXISTS companies (
    company_id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    bse_code VARCHAR(20) UNIQUE NOT NULL,
    sector VARCHAR(100),
    industry VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Create index on bse_code for faster lookups
CREATE INDEX IF NOT EXISTS idx_companies_bse_code ON companies(bse_code);

-- Announcements Table
CREATE TABLE IF NOT EXISTS announcements (
    announcement_id SERIAL PRIMARY KEY,
    company_id INT REFERENCES companies(company_id),
    bse_announcement_id VARCHAR(50) UNIQUE,  -- BSE internal ID for deduplication
    announcement_type VARCHAR(100),
    category VARCHAR(100),
    subcategory VARCHAR(100),
    headline TEXT,
    full_text TEXT,
    pdf_url VARCHAR(500),
    pdf_local_path VARCHAR(500),
    xbrl_url VARCHAR(500),
    exchange_received_time TIMESTAMP,
    exchange_disseminated_time TIMESTAMP,
    announcement_date DATE,
    impact_score FLOAT DEFAULT 0.0,
    processed_flag BOOLEAN DEFAULT FALSE,
    file_size_bytes BIGINT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Create indexes for faster queries
CREATE INDEX IF NOT EXISTS idx_announcements_company_id ON announcements(company_id);
CREATE INDEX IF NOT EXISTS idx_announcements_date ON announcements(announcement_date);
CREATE INDEX IF NOT EXISTS idx_announcements_category ON announcements(category, subcategory);
CREATE INDEX IF NOT EXISTS idx_announcements_processed ON announcements(processed_flag);

-- Entities Table
CREATE TABLE IF NOT EXISTS entities (
    entity_id SERIAL PRIMARY KEY,
    announcement_id INT REFERENCES announcements(announcement_id),
    entity_type VARCHAR(50),  -- Material, Supplier, Partner, Customer, etc.
    name VARCHAR(255),
    quantity VARCHAR(50),
    value_amount DECIMAL(15,2),
    currency VARCHAR(10),
    confidence_score FLOAT DEFAULT 0.0,
    extraction_method VARCHAR(50), -- NLP, Manual, etc.
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create index on announcement_id for faster entity lookups
CREATE INDEX IF NOT EXISTS idx_entities_announcement_id ON entities(announcement_id);
CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(entity_type);

-- Audit Logs Table
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id SERIAL PRIMARY KEY,
    announcement_id INT REFERENCES announcements(announcement_id),
    status VARCHAR(50),        -- Scraped, PDF_Downloaded, NLP_Processed, Indexed
    message TEXT,
    error_details TEXT,
    processing_time_seconds FLOAT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create index on announcement_id and status for monitoring
CREATE INDEX IF NOT EXISTS idx_audit_logs_announcement ON audit_logs(announcement_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_status ON audit_logs(status, created_at);

-- Create triggers for updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_companies_updated_at BEFORE UPDATE ON companies
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_announcements_updated_at BEFORE UPDATE ON announcements
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Views for common queries
CREATE OR REPLACE VIEW announcement_summary AS
SELECT 
    a.announcement_id,
    c.name as company_name,
    c.bse_code,
    a.category,
    a.subcategory,
    a.headline,
    a.announcement_date,
    a.impact_score,
    a.processed_flag,
    a.pdf_local_path,
    COUNT(e.entity_id) as entity_count
FROM announcements a
LEFT JOIN companies c ON a.company_id = c.company_id
LEFT JOIN entities e ON a.announcement_id = e.announcement_id
GROUP BY a.announcement_id, c.name, c.bse_code, a.category, a.subcategory, 
         a.headline, a.announcement_date, a.impact_score, a.processed_flag, a.pdf_local_path;

-- View for recent high-impact announcements
CREATE OR REPLACE VIEW recent_high_impact_announcements AS
SELECT *
FROM announcement_summary
WHERE announcement_date >= CURRENT_DATE - INTERVAL '7 days'
  AND impact_score > 0.7
ORDER BY announcement_date DESC, impact_score DESC;
