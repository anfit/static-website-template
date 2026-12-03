"""Fast checks: the manifest is fresh, block validation bites, the server hides what it must.

    python -m unittest discover -s tests      (stdlib only, a second or two)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".deployer"))

import build  # noqa: E402


class Manifest(unittest.TestCase):
    def test_committed_manifest_is_fresh(self):
        self.assertEqual(build.main(["--check"]), 0, "run python build.py and commit blocks.json")

    def test_every_listed_block_resolves(self):
        data = json.loads((ROOT / "blocks.json").read_text(encoding="utf-8"))
        for b in data["blocks"]:
            self.assertIn(b["category"], data["site"]["categories"])
            if not b["external"]:
                self.assertTrue((ROOT / b["link"]).exists(), b["link"])


class Validation(unittest.TestCase):
    """Run build against a scratch copy so broken blocks never touch the repo."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copy(ROOT / "build.py", self.tmp)
        shutil.copy(ROOT / "site.json", self.tmp)
        (self.tmp / "blocks").mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def block(self, name, meta, page=True):
        d = self.tmp / "blocks" / name
        d.mkdir()
        (d / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        if page:
            (d / "index.html").write_text("<!doctype html>", encoding="utf-8")

    def run_build(self):
        return subprocess.run([sys.executable, "-I", "build.py"], cwd=self.tmp, capture_output=True, text=True)

    def test_good_block(self):
        self.block("2026-01-a", {"title": "A", "summary": "s", "category": "note"})
        self.block("_draft", {}, page=False)  # underscore folders are skipped
        r = self.run_build()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([b["id"] for b in json.loads((self.tmp / "blocks.json").read_text())["blocks"]], ["2026-01-a"])

    def test_rejects(self):
        cases = {
            "Bad_Name": {"title": "A", "summary": "s", "category": "note"},
            "2026-01-nocat": {"title": "A", "summary": "s", "category": "nope"},
            "2026-01-notitle": {"summary": "s", "category": "note"},
        }
        for name, meta in cases.items():
            with self.subTest(name):
                self.block(name, meta)
                self.assertNotEqual(self.run_build().returncode, 0)
                shutil.rmtree(self.tmp / "blocks" / name)

    def test_block_without_page_is_rejected(self):
        self.block("2026-01-a", {"title": "A", "summary": "s", "category": "note"}, page=False)
        self.assertIn("no index.html", self.run_build().stderr)


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import serve
        from http.server import ThreadingHTTPServer

        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
        cls.httpd.RequestHandlerClass.log_message = lambda *a: None
        cls.base = "http://127.0.0.1:%d" % cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def status(self, path):
        try:
            return urllib.request.urlopen(self.base + path).status
        except urllib.error.HTTPError as e:
            return e.code

    def test_public(self):
        for path in ("/", "/health", "/blocks.json", "/assets/style.css", "/blocks/2026-12-hello-world/"):
            with self.subTest(path):
                self.assertEqual(self.status(path), 200)

    def test_headers(self):
        r = urllib.request.urlopen(self.base + "/")
        for name in ("Content-Security-Policy", "X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy",
                     "Permissions-Policy", "Cross-Origin-Opener-Policy", "Cross-Origin-Resource-Policy"):
            with self.subTest(name):
                self.assertTrue(r.headers.get(name), name)
        self.assertIn("frame-ancestors 'none'", r.headers["Content-Security-Policy"])

    def test_content_types(self):
        # module scripts and nosniff need exact types, whatever the host's mimetypes registry says
        for path, ctype in (("/assets/app.js", "text/javascript"), ("/assets/style.css", "text/css"),
                            ("/blocks.json", "application/json"), ("/", "text/html")):
            with self.subTest(path):
                self.assertTrue(urllib.request.urlopen(self.base + path).headers["Content-Type"].startswith(ctype))

    def test_hidden(self):
        for path in ("/build.py", "/README.md", "/CLAUDE.md", "/site.json", "/.git/HEAD", "/.deployer/serve.py",
                     "/blocks/2026-12-hello-world/metadata.json", "/blocks/"):
            with self.subTest(path):
                self.assertEqual(self.status(path), 404)


if __name__ == "__main__":
    unittest.main()
