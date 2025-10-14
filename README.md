# eCourts Scraper

This tool downloads cause list PDFs from eCourts or district court websites, extracts text, searches for a specific case (by CNR or Case Type/Number/Year), and saves results in JSON.

## Setup

1. Create virtualenv

```bash
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\Activate.ps1 on Windows
pip install -r requirements.txt
```

2. Run (examples)

```bash
python ecourts_scraper.py --pdf-list pdfs.txt --download-pdfs --cnr "ABC123456/2025"
python ecourts_scraper.py --index-url "https://example.gov/causelist-index" --download-pdfs --case CRL --case-no 123 --year 2025
```

Output: PDFs and JSON saved under `ecourts_output/` (or specified `--out-dir`).
