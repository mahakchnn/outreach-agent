"""
Run this once to extract text from your resume PDFs into resumes.json.
Place your PDF files in this directory, then update the `resumes` dict below.

Usage:
    python extract_resumes.py
"""

import fitz  # PyMuPDF
import json
import os

# Map each role/angle to a PDF filename
# Add or remove entries to match your own resume versions
resumes = {
    "implementation": "resume_implementation.pdf",
    "product_marketing": "resume_product_marketing.pdf",
    "customer_success": "resume_customer_success.pdf",
    "project_manager": "resume_project_manager.pdf"
}

output = {}
for role, filename in resumes.items():
    if os.path.exists(filename):
        doc = fitz.open(filename)
        text = ""
        for page in doc:
            text += page.get_text()
        output[role] = text
        print(f"Extracted {role}: {len(text)} characters")
    else:
        print(f"Skipped (file not found): {filename}")

with open("resumes.json", "w") as f:
    json.dump(output, f, indent=2)

print("\nDone — resume text saved to resumes.json")
print("You can now delete the PDF files from this directory if you prefer.")
