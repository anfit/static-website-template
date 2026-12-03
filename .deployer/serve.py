"""Minimal read-only static file server for the release directory (loopback only).

Serves the repository root as-is: /health for the healthcheck, the host certbot webroot for
ACME challenges, 404 for dotfiles, source files and directory listings. With SITE_REDIRECT_TO set
it answers everything else with a 308 (use it for www -> apex). Stdlib only, Python >= 3.9.
"""
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), ".."))
REDIRECT_TO = os.environ.get("SITE_REDIRECT_TO", "").rstrip("/")  # when set, answer everything with a 308 (www -> apex)
ACME_DIR = "/var/www/html/.well-known/acme-challenge"  # host-managed certbot webroot
ACME_PREFIX = "/.well-known/acme-challenge/"
HIDDEN_FILES = {"build.py", "CLAUDE.md", "README.md", "metadata.json", "site.json"}

# Response headers on every answer. Loosen CSP deliberately and per need (e.g. add
# https://fonts.googleapis.com to style-src and https://fonts.gstatic.com to font-src for web fonts).
# Inline <style> is allowed so a block page can carry its own styles; scripts must be files on this origin.
CSP = "; ".join((
    "default-src 'self'",
    "img-src 'self' data:",
    "style-src 'self' 'unsafe-inline'",
    "script-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "require-trusted-types-for 'script'",
))
SECURITY_HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin-allow-popups",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=()",
    # Only honoured over HTTPS (nginx terminates TLS). Add includeSubDomains/preload once every subdomain is HTTPS.
    "Strict-Transport-Security": "max-age=31536000",
}
# Explicit types so nosniff and module scripts work regardless of the host's mimetypes registry.
TYPES = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml",
    ".txt": "text/plain; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".avif": "image/avif", ".gif": "image/gif", ".ico": "image/x-icon",
    ".woff2": "font/woff2", ".pdf": "application/pdf", ".mp4": "video/mp4", ".webm": "video/webm",
}


class Handler(SimpleHTTPRequestHandler):
    server_version = "site"
    sys_version = ""
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, **TYPES}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def _allowed(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path == "/health":
            return "health"
        if path.startswith(ACME_PREFIX):
            return "acme" if "/" not in path[len(ACME_PREFIX):] and ".." not in path else None
        parts = [p for p in path.split("/") if p]
        if any(p.startswith(".") for p in parts) or (parts and parts[-1] in HIDDEN_FILES):
            return None
        return "file"

    def _dispatch(self, head):
        kind = self._allowed()
        if REDIRECT_TO and kind not in ("health", "acme"):
            self.send_response(308)
            self.send_header("Location", REDIRECT_TO + self.path)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if kind is None:
            return self.send_error(404)
        if kind == "health":
            body = b"ok\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not head:
                self.wfile.write(body)
            return
        if kind == "acme":
            self.directory = ACME_DIR
            self.path = "/" + self.path[len(ACME_PREFIX):]
        else:
            self.directory = ROOT
        return (super().do_HEAD if head else super().do_GET)()

    def do_GET(self):
        self._dispatch(False)

    def do_HEAD(self):
        self._dispatch(True)

    def do_POST(self):
        self._dispatch(True) if REDIRECT_TO else self.send_error(405)

    def list_directory(self, path):
        self.send_error(404)

    def end_headers(self):
        p = self.path.split("?", 1)[0]
        if not p.endswith((".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".svg", ".woff2")):  # code/markup always revalidates
            self.send_header("Cache-Control", "no-cache")
        else:
            self.send_header("Cache-Control", "public, max-age=3600")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    host, port = sys.argv[1].rsplit(":", 1)
    ThreadingHTTPServer((host, int(port)), Handler).serve_forever()
