from http.server import HTTPServer, BaseHTTPRequestHandler
import time

PORT = 8009

class EvilHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.lower()
        if path.endswith("/fake.pdf"):
            data = b"<html><body>Not a PDF</body></html>"
            self.send_response(200)
            self.send_header('Content-Type', 'application/pdf')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif path.endswith("/trunc.pdf"):
            data = b"This is truncated content not a pdf"
            self.send_response(200)
            self.send_header('Content-Type', 'application/pdf')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif path.endswith("/big.pdf"):
            chunk = b"0" * 1024 * 1024
            self.send_response(200)
            self.send_header('Content-Type', 'application/pdf')
            self.send_header('Content-Length', str(60 * 1024 * 1024))
            self.end_headers()
            for i in range(60):
                self.wfile.write(chunk)
                self.wfile.flush()
                time.sleep(0.01)
        elif path.endswith("/real.pdf"):
            data = b"%PDF-1.4\n%\xE2\xE3\xCF\xD3\n1 0 obj\n<<>>\nendobj\n"
            self.send_response(200)
            self.send_header('Content-Type', 'application/pdf')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return

def run_server():
    srv = HTTPServer(('127.0.0.1', PORT), EvilHandler)
    print(f"Starting evil server on http://127.0.0.1:{PORT}")
    srv.serve_forever()

if __name__ == "__main__":
    run_server()
