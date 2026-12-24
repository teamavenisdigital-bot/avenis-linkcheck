import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from linkcheck import audit


class LinkTests(unittest.TestCase):
    def check_site(self, html, prefix="/", **kwargs):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "docs").mkdir()
            (root / "docs/index.html").write_text(html, encoding="utf-8")
            (root / "index.html").write_text('<h1 id="plans">Plans</h1>')
            (root / "a b.png").touch()
            return audit(root, prefix, **kwargs)["issues"]

    def test_relative_and_encoded(self):
        self.assertEqual(self.check_site('<img src="../a%20b.png?v=2"><a href="/#plans">'), [])

    def test_missing(self):
        self.assertEqual(self.check_site('<p>Help</p>\n<a href="/help/">'), [
            dict(file="docs/index.html", line=2, link="/help/", reason="missing file")])

    def test_anchor(self):
        self.assertEqual(self.check_site('<a href="/#pricing">')[0]["reason"], "missing anchor")

    def test_directory(self):
        self.assertEqual(self.check_site('<a href="/docs#faq"><div id="faq">'), [])

    def test_external(self):
        self.assertEqual(self.check_site('<a href="//example.org"><a href="mailto:a@example.org">'), [])

    def test_base(self):
        self.assertEqual(self.check_site('<base href="/"><a href="index.html#plans">'), [])

    def test_case(self):
        self.assertEqual(self.check_site('<img src="/A%20b.png">')[0]["reason"], "missing file")

    def test_responsive(self):
        html = '<img srcset="/a%20b.png 1x, large.png 2x">'
        self.assertEqual([i["link"] for i in self.check_site(html)], ["large.png"])

    def test_data_uri(self):
        html = '<source srcset="data:image/png;base64,AAAA 1x, /a%20b.png 2x">'
        self.assertEqual(self.check_site(html), [])

    def test_preload(self):
        html = '<link rel="preload" imagesrcset="hero.jpg 640w, /a%20b.png 960w">'
        self.assertEqual(self.check_site(html)[0]["link"], "hero.jpg")

    def test_no_descriptor(self):
        html = '<img srcset="small.jpg, /a%20b.png 2x">'
        self.assertEqual(len(self.check_site(html)), 1)

    def test_subdirectory(self):
        html = '<a href="/blog/#plans"><img src="../a%20b.png"><a href="/blog/docs/">'
        self.assertEqual(self.check_site(html, "/blog"), [])

    def test_boundary(self):
        html = '<a href="/blogs/other"><a href="/blog/gone">'
        self.assertEqual([i["link"] for i in self.check_site(html, "/blog/")], ["/blog/gone"])

    def test_invalid_prefix(self):
        with self.assertRaises(ValueError):
            self.check_site("<div>", "../bad")

    def test_origin_default_unchanged(self):
        html = '<a href="https://example.org/gone"><img src="//example.org/gone.png">'
        self.assertEqual(self.check_site(html), [])

    def test_origin_missing_and_valid(self):
        html = ('<img src="https://example.org/gone.png">'
                '<a href="https://example.org/#plans">'
                '<img src="https://example.org/a%20b.png?v=2">'
                '<a href="https://example.org/#missing">')
        self.assertEqual(
            [(i["link"], i["reason"]) for i in self.check_site(html, origin="https://example.org")],
            [("https://example.org/gone.png", "missing file"),
             ("https://example.org/#missing", "missing anchor")])

    def test_origin_scheme_host_and_port(self):
        html = ('<a href="https://example.org.evil/gone">'
                '<a href="https://other.example.org/gone">'
                '<a href="http://example.org/gone">'
                '<a href="https://example.org:444/gone">'
                '<a href="https://EXAMPLE.ORG:443/gone">'
                '<a href="//example.org/gone2">')
        self.assertEqual(
            [i["link"] for i in self.check_site(html, origin="https://example.org/")],
            ["https://EXAMPLE.ORG:443/gone", "//example.org/gone2"])

    def test_origin_nondefault_port(self):
        html = ('<a href="https://example.org/gone">'
                '<a href="https://example.org:8443/gone">')
        self.assertEqual(
            [i["link"] for i in self.check_site(html, origin="https://example.org:8443")],
            ["https://example.org:8443/gone"])

    def test_origin_deployment_prefix(self):
        html = ('<a href="https://example.org/blog#plans">'
                '<img src="https://example.org/blog/a%20b.png">'
                '<img src="https://example.org/blog/gone.png">'
                '<a href="https://example.org/blogs/gone">'
                '<a href="https://example.org/gone">'
                '<a href="../">')
        self.assertEqual(
            [i["link"] for i in self.check_site(html, "/blog/", origin="https://example.org")],
            ["https://example.org/blog/gone.png"])

    def test_origin_base(self):
        html = '<base href="https://example.org/blog/"><a href="#plans"><img src="gone.png">'
        self.assertEqual(
            [i["link"] for i in self.check_site(html, "/blog/", origin="https://example.org")],
            ["gone.png"])
        external = '<base href="https://elsewhere.example/"><img src="gone.png">'
        self.assertEqual(self.check_site(external, origin="https://example.org"), [])

    def test_invalid_origin(self):
        for origin in ("", "example.org", "ftp://example.org", "https://", "https://example.org/path",
                       "https://example.org?x=1", "https://example.org#x",
                       "https://user@example.org", "https://example.org:bad",
                       "https://example.org:65536", "https://ex ample.org"):
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                self.check_site("<div>", origin=origin)

    def test_origin_cli(self):
        script = Path(__file__).with_name("linkcheck.py")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "index.html").write_text('<img src="https://example.org/blog/gone.png">')
            cmd = [sys.executable, str(script), folder, "--base-path", "/blog/", "--json"]
            default = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(default.returncode, 0)
            self.assertEqual(json.loads(default.stdout), {"pages": 1, "issues": []})
            enabled = subprocess.run(cmd + ["--origin", "https://example.org"],
                                     capture_output=True, text=True)
            self.assertEqual(enabled.returncode, 1)
            self.assertEqual(json.loads(enabled.stdout)["issues"][0]["reason"], "missing file")
            invalid = subprocess.run(cmd + ["--origin", "https://example.org/blog/"],
                                     capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("Use an HTTP(S) origin", invalid.stderr)
