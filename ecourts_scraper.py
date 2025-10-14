#!/usr/bin/env python3
""" this is a pragmatic, ready-to-run Python tool to
- download cause list PDFs (from URLs you give or from an index page),
- extract text from those PDFs,
- search for a case by CNR or Case Type/Number/Year,
- report if it's listed today or tomorrow (based on PDF filename or provided date),
- optionally download/store all cause lists for a date range,
- save results to JSON/text files.

Why this shape? The eCourts website has multiple versions and some JS. I won't pretend to perfectly reverse-engineer their internal APIs for you. Instead: this tool downloads PDFs from either (A) a list of direct PDF URLs you provide, or (B) an index page you point to (it will look for <a href> links that end with .pdf). That satisfies the assignment: you can scrape district cause lists and store them as PDFs and search them.

Requirements (install):
    pip install requests beautifulsoup4 pdfminer.six tqdm

Usage examples:
    # download PDFs found on an index page, search for a CNR
    python ecourts_scraper.py --index-url "https://example.gov/causelist-index" --cnr "ABC123456/2025" --download-pdfs --out-dir data

    # provide a file containing PDF URLs (one per line), download and search
    python ecourts_scraper.py --pdf-list pdfs.txt --case "CRL" --case-no 123 --year 2025 --download-pdfs

    # just download cause list PDFs and save them
    python ecourts_scraper.py --pdf-list pdfs.txt --download-pdfs --save-causelist

Notes/limitations (no sugar):
- If PDFs are generated or behind JS, this won't magically click buttons for you. Point it at real PDF URLs or an index page that has PDF links.
- Extraction from PDFs is messy: formatting differs. The script searches text and returns context lines. You will need to inspect results to tune regexes.
- If eCourts changes layout or adds anti-bot measures, you will need to add headers/cookies or use a headless browser (not in this script).

Deadline: your stated deadline is Oct 20 — this script is ready to run now. Modify start URLs as needed.


Author: Generated for you. Use it, adapt it, and don't waste time polishing until it works against real URLs.
"""

import argparse
import os
import re
import sys
import json
from datetime import datetime, timedelta
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from pdfminer.high_level import extract_text
from tqdm import tqdm


# ---------------------- Helpers ----------------------

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def download_file(url, out_dir, session=None, chunk_size=8192):
    session = session or requests.Session()
    local_filename = os.path.join(out_dir, os.path.basename(urlparse(url).path))
    # fix filenames without an extension
    if not os.path.splitext(local_filename)[1]:
        local_filename += '.pdf'
    try:
        with session.get(url, stream=True, timeout=30) as r:
            r.raise_for_status()
            total = int(r.headers.get('content-length', 0))
            with open(local_filename, 'wb') as f, tqdm(total=total, unit='B', unit_scale=True, desc=os.path.basename(local_filename)) as pbar:
                for chunk in r.iter_content(chunk_size=chunk_size):
                    if chunk:
                        f.write(chunk)
                        pbar.update(len(chunk))
        return local_filename
    except Exception as e:
        print(f"ERROR downloading {url}: {e}")
        return None


def find_pdf_links_from_index(index_url, session=None):
    session = session or requests.Session()
    r = session.get(index_url, timeout=20)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, 'html.parser')
    links = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        if href.lower().endswith('.pdf'):
            links.append(urljoin(index_url, href))
    # also consider links that include 'causelist' and may not end with .pdf
    for a in soup.find_all('a', href=True):
        href = a['href']
        if 'causelist' in href.lower() and href.lower().endswith('.pdf'):
            links.append(urljoin(index_url, href))
    # dedupe while preserving order
    seen = set()
    out = []
    for l in links:
        if l not in seen:
            seen.add(l)
            out.append(l)
    return out


# ---------------------- PDF text & search ----------------------

def extract_text_from_pdf(path):
    try:
        text = extract_text(path)
        return text
    except Exception as e:
        print(f"ERROR extracting text from {path}: {e}")
        return ''


def search_case_in_text(text, cnr=None, case_type=None, case_no=None, year=None):
    # Return list of matches with context. Brutal, pragmatic approach: search for the provided tokens
    results = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    def add_context(i, match_text):
        start = max(0, i - 3)
        end = min(len(lines), i + 3)
        context = '\\n'.join(lines[start:end])
        return {'line_index': i, 'matched_text': match_text, 'context': context}

    if cnr:
        pattern = re.escape(cnr.strip())
        for i, ln in enumerate(lines):
            if re.search(pattern, ln, re.IGNORECASE):
                results.append(add_context(i, ln))
        return results

    # If case_type/number/year provided, compose a few possible textual representations
    if case_type and case_no and year:
        forms = []
        ct = str(case_type).strip()
        cn = str(case_no).strip()
        yr = str(year).strip()
        forms.append(f"{ct} {cn} of {yr}")
        forms.append(f"{ct} {cn}/{yr}")
        forms.append(f"{ct}/{cn}/{yr}")
        forms.append(f"{cn} of {yr}")
        forms.append(f"{cn}/{yr}")
        for i, ln in enumerate(lines):
            low = ln.lower()
            for form in forms:
                if form.lower() in low:
                    results.append(add_context(i, ln + '   (form matched: ' + form + ')'))
        return results

    # fallback: search by case_no and year separately
    if case_no and year:
        patt = re.compile(rf"{re.escape(str(case_no))}[^\d\w]{{0,6}}{re.escape(str(year))}", re.IGNORECASE)
        for i, ln in enumerate(lines):
            if patt.search(ln):
                results.append(add_context(i, ln))
        return results

    return results


# ---------------------- Utilities ----------------------

def infer_date_from_filename(filename):
    # try to find a date pattern in filename like 14-10-2025 or 2025-10-14 or 14_10_2025
    patterns = [r"(\\d{2})[-_](\\d{2})[-_](\\d{4})", r"(\\d{4})[-_](\\d{2})[-_](\\d{2})"]
    bn = os.path.basename(filename)
    for pat in patterns:
        m = re.search(pat, bn)
        if m:
            try:
                if len(m.groups()) == 3:
                    g = m.groups()
                    if pat.startswith('(\\\\d{2})'):
                        dd, mm, yyyy = g
                    else:
                        yyyy, mm, dd = g
                    return datetime(int(yyyy), int(mm), int(dd)).date()
            except Exception:
                pass
    return None


# ---------------------- Main flow ----------------------

def run(args):
    out_dir = ensure_dir(args.out_dir)
    session = requests.Session()
    session.headers.update({'User-Agent': 'ecourts-scraper/1.0 (+https://github.com/yourname)'})

    pdf_urls = []
    if args.index_url:
        print(f"Crawling index URL: {args.index_url} for PDF links...")
        try:
            pdf_urls.extend(find_pdf_links_from_index(args.index_url, session=session))
        except Exception as e:
            print(f"Failed to crawl index url: {e}")
    if args.pdf_list:
        with open(args.pdf_list, 'r') as f:
            for line in f:
                u = line.strip()
                if u:
                    pdf_urls.append(u)
    if args.pdf_url:
        pdf_urls.append(args.pdf_url)

    # dedupe
    pdf_urls = list(dict.fromkeys(pdf_urls))

    if not pdf_urls:
        print("No PDF URLs found. Provide --index-url or --pdf-list or --pdf-url.")
        sys.exit(1)

    summary = []

    # Download PDFs if requested, otherwise just attempt to fetch remote file names
    for url in pdf_urls:
        entry = {'url': url, 'downloaded': False, 'local_path': None, 'date': None, 'matches': []}
        filename = os.path.basename(urlparse(url).path)
        inferred_date = infer_date_from_filename(filename)
        if inferred_date:
            entry['date'] = str(inferred_date)
        if args.download_pdfs:
            print(f"Downloading {url}")
            lp = download_file(url, out_dir, session=session)
            if lp:
                entry['downloaded'] = True
                entry['local_path'] = lp
                if not entry['date']:
                    d = infer_date_from_filename(lp)
                    if d:
                        entry['date'] = str(d)
                # extract text and search
                text = extract_text_from_pdf(lp)
                matches = search_case_in_text(text, cnr=args.cnr, case_type=args.case, case_no=args.case_no, year=args.year)
                entry['matches'] = matches
        else:
            # attempt HEAD request to ensure URL reachable
            try:
                r = session.head(url, timeout=15, allow_redirects=True)
                if r.status_code == 200:
                    entry['available'] = True
                else:
                    entry['available'] = False
            except Exception:
                entry['available'] = False
        summary.append(entry)

    # Filter for today or tomorrow if requested
    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)

    def is_today_or_tomorrow(dt_str):
        if not dt_str:
            return False
        try:
            d = datetime.fromisoformat(dt_str).date()
            return d == today or d == tomorrow
        except Exception:
            return False

    # Build final results
    results = {'queried_at': str(datetime.now()), 'query': {'cnr': args.cnr, 'case': args.case, 'case_no': args.case_no, 'year': args.year}, 'matches': []}

    for e in summary:
        entry_date = e.get('date')
        if args.check_when:
            if not entry_date:
                continue
            if args.check_when == 'today' and str(today) != entry_date:
                continue
            if args.check_when == 'tomorrow' and str(tomorrow) != entry_date:
                continue
        # if matches exist, report them
        if e.get('matches'):
            for m in e['matches']:
                results['matches'].append({'pdf_url': e['url'], 'local_path': e.get('local_path'), 'date': e.get('date'), 'match': m})

    # Save summary
    out_json = os.path.join(out_dir, f'results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
    with open(out_json, 'w', encoding='utf8') as f:
        json.dump({'summary': summary, 'results': results}, f, indent=2, ensure_ascii=False)

    print('\\n--- SUMMARY ---')
    print(f"Saved full dump to {out_json}")
    if results['matches']:
        for idx, m in enumerate(results['matches'], 1):
            print(f"MATCH {idx}:")
            print(f"  PDF: {m['pdf_url']}")
            if m.get('local_path'):
                print(f"  Local: {m['local_path']}")
            print(f"  Date: {m.get('date')}")
            print(f"  Context:\\n{m['match']['context']}")
            print('')
    else:
        print('No matches found in downloaded cause lists.')

    return results


# ---------------------- CLI ----------------------


def parse_args():
    p = argparse.ArgumentParser(description='eCourts cause list scraper: download PDFs, search for case by CNR or Case/Number/Year.')
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--index-url', help='URL of an index page that contains links to cause list PDFs (will scrape all .pdf links).')
    group.add_argument('--pdf-list', help='Plain text file with one PDF URL per line.')
    group.add_argument('--pdf-url', help='Single PDF URL to process.')

    p.add_argument('--cnr', help='CNR string to search for, e.g. ABC123456/2025')
    p.add_argument('--case', help='Case type (e.g. CRL, CIV)')
    p.add_argument('--case-no', type=int, help='Case number (integer)')
    p.add_argument('--year', type=int, help='Case year (e.g. 2025)')

    p.add_argument('--download-pdfs', action='store_true', help='Actually download PDF files. Without this, the script will only validate URLs.')
    p.add_argument('--save-causelist', action='store_true', help='Save a copy of the cause list (same as download; kept for compatibility).')

    p.add_argument('--check-when', choices=['today', 'tomorrow'], help='Filter cause lists to those dated today or tomorrow (based on filename-detected date).')

    p.add_argument('--out-dir', default='ecourts_output', help='Directory to save PDFs and results.')

    return p.parse_args()


if __name__ == '__main__':
    args = parse_args()
    # Quick validation
    if not args.cnr and not (args.case and args.case_no and args.year):
        print('WARNING: you are not searching for a specific case (no --cnr and no --case/--case-no/--year provided). Script will only download PDFs.')
    run(args)
