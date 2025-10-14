import os
import threading
import time
import tempfile
from evil_server import run_server
from ecourts_scraper import download_file, ensure_dir

BASE = "http://127.0.0.1:8009"
OUT = os.path.join(tempfile.gettempdir(), "ecourts_test_out")
ensure_dir(OUT)


def start_evil_server_in_thread():
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    time.sleep(0.5)
    return t


def test_fake_pdf_rejected():
    start_evil_server_in_thread()
    p = download_file(BASE + "/fake.pdf", OUT, timeout=5, max_bytes=5*1024*1024)
    assert p is None, "Downloader should reject fake HTML files masquerading as PDFs"


def test_truncated_rejected():
    p = download_file(BASE + "/trunc.pdf", OUT, timeout=5, max_bytes=5*1024*1024)
    assert p is None, "Truncated non-PDF content should be rejected"


def test_big_file_rejected():
    p = download_file(BASE + "/big.pdf", OUT, timeout=5, max_bytes=10*1024*1024)
    assert p is None, "Downloader should abort files bigger than max_bytes"


def test_real_pdf_accepted():
    p = download_file(BASE + "/real.pdf", OUT, timeout=5, max_bytes=5*1024*1024)
    assert p is not None and os.path.exists(p), "Valid small PDF-like content should be saved"
    if p and os.path.exists(p):
        os.remove(p)
