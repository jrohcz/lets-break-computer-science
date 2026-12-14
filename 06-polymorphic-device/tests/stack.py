"""Small reproducible Linux delivery baseline for COMPARISON.md. No network beyond loopback."""
import http.client
import http.server
from pathlib import Path
import sqlite3
import sys


def main():
    directory = Path(sys.argv[1])
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    payloads = [(directory / (name + ".pd6")).read_bytes() for name in ("meeting", "breathe")]
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE jobs (id INTEGER PRIMARY KEY, payload BLOB NOT NULL)")
    db.executemany("INSERT INTO jobs (payload) VALUES (?)", [(p,) for p in payloads])
    db.commit()

    class Jobs(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ("/jobs/1", "/jobs/2"):
                self.send_error(404)
                return
            body, = db.execute("SELECT payload FROM jobs WHERE id=?", (int(self.path[-1]),)).fetchone()
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with http.server.HTTPServer(("127.0.0.1", 0), Jobs) as server:
        server.timeout = 3
        for _ in range(days):
            for job, expected in enumerate(payloads, start=1):
                client = http.client.HTTPConnection(*server.server_address, timeout=3)
                client.request("GET", f"/jobs/{job}")
                server.handle_request()
                response = client.getresponse()
                assert response.status == 200 and response.read() == expected
                client.close()
    print("days", days, "verified body bytes", days * sum(map(len, payloads)), "SQLite bytes", len(db.serialize()))
    db.close()


if __name__ == "__main__":
    main()
