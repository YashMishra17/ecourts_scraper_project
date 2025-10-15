#  eCourts Cause-List Scraper

A **Python-based automation tool** that downloads daily **cause-list PDFs** from Indian eCourts portals, extracts their text, and searches for cases by **CNR** or **Case Type/Number/Year**.  
This project demonstrates **real-world data scraping, unstructured text extraction**, and **CLI-driven automation** — all built with clean, maintainable Python.

---

##  Project Overview

###  Problem
Indian district court websites publish daily *cause lists* as PDFs. These PDFs are inconsistent, scattered across portals, and not searchable — which makes it hard to check if a specific case is listed.

###  Solution
This tool automates the full workflow:
1. Crawls an index page (or uses a provided list of URLs)  
2. Downloads all cause-list PDFs  
3. Extracts text using `pdfminer.six`  
4. Searches for target cases  
5. Saves structured search results with context in JSON or text files

You can quickly check whether a case appears in today’s or tomorrow’s cause list — all via command line.

---

##  Tech Stack

| Layer | Technology |
|-------|-------------|
| **Language** | Python 3 |
| **HTTP & Parsing** | `requests`, `BeautifulSoup4` |
| **PDF Processing** | `pdfminer.six` |
| **CLI & Utilities** | `argparse`, `tqdm`, `json`, `re`, `datetime` |
| **Testing** | `pytest` |
| **Other** | Works on Linux, macOS, Windows; no browser required |

---

##  Key Features

-  **Index crawler** — finds PDF links on eCourts index pages  
-  **Downloader** — fetches PDFs efficiently with progress bars  
-  **Text extractor** — converts PDFs to searchable text  
-  **Search engine** — matches cases by CNR or Case Type/Number/Year  
-  **Results exporter** — saves structured results and matched contexts  
-  **Robust design** — handles broken links, network issues, malformed PDFs  
-  **Extensible architecture** — easy to plug in Selenium/Playwright for JS-heavy sites  

---

##  Installation & Setup

###  Clone the Repository

git clone https://github.com/yourusername/ecourts_scraper_project.git
cd ecourts_scraper_project
 Install Dependencies

pip install -r requirements.txt
 Usage Examples
Crawl an index page, download PDFs, and search by CNR

python ecourts_scraper.py \
  --index-url "https://districtcourt.gov.in/causelist" \
  --cnr "ABC123456/2025" \
  --download-pdfs \
  --out-dir data
Use a text file with PDF URLs

python ecourts_scraper.py \
  --pdf-list pdfs.txt \
  --case "CRL" \
  --case-no 123 \
  --year 2025 \
  --download-pdfs
Example Output
objective
Crawling index URL: https://districtcourt.gov.in/causelist
Found 12 PDFs
Searching for case: ABC123456/2025
 Match found in CL_14-10-2025.pdf
Context:
  CRL 123/2025 - Listed before Hon’ble Judge ...
Output Folder
kotlin

data/
 ├── CL_14-10-2025.pdf
 ├── extracted_texts/
 ├── results.json
 └── logs.txt
 Command-Line Arguments
Flag	Description
--index-url	URL of an index page containing links to cause-list PDFs
--pdf-list	File with one PDF URL per line
--pdf-url	Single PDF URL
--cnr	Case CNR number to search
--case	Case type (e.g., CRL, CIVIL)
--case-no	Case number
--year	Case year
--download-pdfs	Enable PDF downloading
--out-dir	Output directory (default: data/)

 Testing
Run all tests using:
pytest tests/

