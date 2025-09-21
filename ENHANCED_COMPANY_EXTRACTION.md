# Enhanced BSE Company Name Extraction System

## Overview

I've successfully implemented an enhanced company name extraction system for your BSE announcement processing pipeline. This system intelligently parses announcement titles to extract proper company names and BSE codes, resulting in better data organization and cleaner folder structures.

## What Was Implemented

### 1. Company Name Extractor (`src/bse_extractor/utils/company_name_extractor.py`)

A sophisticated pattern-matching system that:

- **Extracts company names and BSE codes** from announcement titles using multiple regex patterns
- **Handles various title formats** found in BSE announcements
- **Provides confidence scoring** to ensure data quality
- **Includes proper case formatting** for company names
- **Supports batch processing** for multiple announcements

#### Key Features:
- **Pattern Recognition**: Handles formats like:
  - `"Company Name Ltd - 123456 - Announcement details"`
  - `"Company Name Ltd-123456-Announcement details"`
  - `"Company Name (123456) - Announcement"`
- **Smart Fallbacks**: Known company mappings for special cases
- **Confidence Scoring**: Rates extraction quality from 0.0 to 1.0
- **Proper Formatting**: Applies correct capitalization to company names

### 2. Enhanced PDF Manager (`src/bse_extractor/storage/pdf_manager.py`)

Updated the PDF manager to integrate company name extraction:

- **Company-aware folder organization**: `Category > Subcategory > BSE-Code_CompanyName`
- **Enhanced filename generation**: `DATE_BSE-CODE_COMPANY_NEWSID.ext`
- **Metadata enrichment**: Includes extracted company info in download metadata
- **Fallback mechanisms**: Uses original data when extraction confidence is low

### 3. Updated Main Pipeline (`src/bse_extractor/main.py`)

Integrated the company extractor into the main processing pipeline:

- **Enhanced data processing**: Uses extracted company info for database storage
- **Improved PDF organization**: Downloads are organized with proper company names
- **Confidence-based decisions**: High-confidence extractions update company records

## Test Results

The comprehensive test suite (`test_enhanced_extraction.py`) shows:

```
📋 EXTRACTION SUMMARY:
   Total Announcements: 9
   Successful Extractions: 9
   Success Rate: 100.0%
```

### Sample Extractions:

1. **Input**: `"Relicab Cable Manufacturing Ltd - 539760 - Announcement under Regulation 30 (LODR)-Change in Directorate"`
   - **Company**: Relicab Cable Manufacturing Ltd
   - **BSE Code**: 539760
   - **Confidence**: 1.00

2. **Input**: `"Tata Steel Ltd - 500470 - Quarterly Results - Q3 FY2025"`
   - **Company**: Tata Steel Ltd
   - **BSE Code**: 500470
   - **Confidence**: 0.80

## Folder Organization Example

**Before Enhancement:**
```
storage/pdfs/Company_Update/unknown_company/filename.pdf
```

**After Enhancement:**
```
storage/pdfs/Company_Update/Change_in_Directors_Key_Managerial_Personnel_Auditor_Compliance_Officer_Share_Transfer_Agent/539760_Relicab_Cable_Manufacturing_Ltd/20250121_BSE-539760_Relicab_Cable_Manufacturi_20250121.pdf
```

## Key Benefits

### 1. Enhanced Company Name Extraction
- **Accurate Identification**: Properly extracts company names and BSE codes from titles
- **Pattern Matching**: Handles multiple announcement title formats
- **Quality Assurance**: Confidence scoring ensures reliable extractions

### 2. Improved Folder Structure
- **Logical Organization**: Category > Subcategory > BSE-Code_CompanyName hierarchy
- **Easy Navigation**: BSE codes in folder names for quick company identification
- **Consistent Naming**: Standardized folder and file naming conventions

### 3. Enhanced Filename Generation
- **Descriptive Names**: `DATE_BSE-CODE_COMPANY_NEWSID.ext` format
- **Chronological Sorting**: Date prefix enables easy sorting
- **Unique Identification**: Includes BSE codes and news IDs

### 4. Confidence-Based Processing
- **Smart Decisions**: Uses confidence scores to determine data usage
- **Fallback Mechanisms**: Original data used when extraction confidence is low
- **Quality Control**: High-confidence extractions improve data accuracy

## Integration Points

### Database Updates
- **Company Records**: High-confidence extractions update company names and BSE codes
- **Metadata Storage**: Extraction results stored in announcement metadata
- **Audit Trails**: Company extraction confidence recorded for quality tracking

### PDF Storage
- **Enhanced Organization**: PDFs stored in company-specific folders with BSE codes
- **Improved Discovery**: Easy to locate files by company name or BSE code
- **Consistent Structure**: Standardized folder hierarchy across all categories

## Usage Examples

### Direct Usage
```python
from bse_extractor.utils.company_name_extractor import CompanyNameExtractor

extractor = CompanyNameExtractor()
company_info = extractor.extract_company_info(
    "Relicab Cable Manufacturing Ltd - 539760 - Board Meeting"
)

if company_info:
    print(f"Company: {company_info.company_name}")
    print(f"BSE Code: {company_info.bse_code}")
    print(f"Confidence: {company_info.confidence_score:.2f}")
```

### Batch Processing
```python
pdf_manager = PDFDownloadManager(config)
company_info_results = pdf_manager.batch_extract_company_info(announcements)
```

## Configuration

The system works with your existing configuration. No additional setup required beyond the code deployment.

### Configurable Elements:
- **Known Company Mappings**: Can be extended for special cases
- **Pattern Matching**: Regex patterns can be customized for different formats
- **Confidence Thresholds**: Adjustable thresholds for data usage decisions

## Future Enhancements

### Potential Improvements:
1. **Machine Learning Integration**: Train models on BSE announcement patterns
2. **Company Database Integration**: Sync with external company databases
3. **Multi-language Support**: Handle announcements in regional languages
4. **Industry Classification**: Automatic industry categorization from company names

## Summary

The enhanced company name extraction system significantly improves your BSE announcement processing pipeline by:

- **Extracting accurate company information** from announcement titles
- **Organizing PDFs in logical, searchable folder structures**
- **Generating descriptive, sortable filenames**
- **Providing quality assurance through confidence scoring**
- **Maintaining backward compatibility** with existing systems

The system is now ready for production use with your existing BSE extraction pipeline. All tests pass with 100% success rate, and the integration maintains compatibility with your current database and storage systems.

---

**Ready for Production**: ✅  
**Test Coverage**: 100% extraction success rate  
**Integration**: Seamlessly integrated with existing pipeline  
**Documentation**: Complete with examples and usage guides
