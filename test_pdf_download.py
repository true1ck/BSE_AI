#!/usr/bin/env python3
import sys
sys.path.insert(0, 'src')
from bse_extractor.main import BSEExtractorOrchestrator

print("Testing PDF download with new folder structure...")

# Initialize and download just a few PDFs
orchestrator = BSEExtractorOrchestrator()
orchestrator.initialize_components()

# Download only 5 PDFs to test the new structure
result = orchestrator.download_pdfs(limit=5)
print("PDF Download Results:")
print(f"Total: {result['total']}")
print(f"Successful: {result['successful']}")
print(f"Failed: {result['failed']}")

orchestrator.cleanup()
print("Test completed!")
