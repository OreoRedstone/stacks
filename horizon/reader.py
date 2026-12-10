"""Read-only briefing archive; credentials and configuration are never mounted here."""

from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from urllib.parse import urlsplit


REPORTS = Path("/reports")
REPORT_NAME = re.compile(r"horizon-\d{4}-\d{2}-\d{2}-en\.md")


def page(path):
    if path == "/":
        names = sorted(
            (p.name for p in REPORTS.glob("*.md") if REPORT_NAME.fullmatch(p.name)),
            reverse=True,
        )
        body = "<ul>" + "".join(f'<li><a href="/{n}">{n}</a></li>' for n in names) + "</ul>"
        if not names:
            body = "<p>No briefings yet. Complete ChatGPT sign-in and run Horizon.</p>"
    elif REPORT_NAME.fullmatch(path.removeprefix("/")):
        try:
            content = (REPORTS / path.removeprefix("/")).read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        body = '<a href="/">All briefings</a><pre>' + escape(content) + "</pre>"
    else:
        return None
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Horizon briefings</title><style>body{font:18px system-ui;max-width:900px;'
        'margin:2rem auto;padding:0 1rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;'
        'font:inherit}</style><h1>Horizon</h1>' + body + "</html>"
    ).encode("utf-8")


class Reader(BaseHTTPRequestHandler):
    def do_GET(self):
        body = page(urlsplit(self.path).path)
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Reader).serve_forever()
