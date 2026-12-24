import tempfile
import unittest
from pathlib import Path

from linkcheck import audit


class LinkTests(unittest.TestCase):
    def check_site(self, html, prefix="/"):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "docs").mkdir()
            (root / "docs/index.html").write_text(html, encoding="utf-8")
            (root / "index.html").write_text('<h1 id="plans">Plans</h1>')
            (root / "a b.png").touch()
            return audit(root, prefix)["issues"]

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
