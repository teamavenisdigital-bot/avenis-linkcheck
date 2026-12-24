import tempfile
import unittest
from pathlib import Path

from linkcheck import audit


class LinkTests(unittest.TestCase):
    def check_site(self, html):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "docs").mkdir()
            (root / "docs/index.html").write_text(html, encoding="utf-8")
            (root / "index.html").write_text('<h1 id="plans">Plans</h1>')
            (root / "a b.png").touch()
            return audit(root)["issues"]

    def test_relative_and_encoded(self):
        self.assertEqual(self.check_site('<img src="../a%20b.png?v=2"><a href="/#plans">'), [])

    def test_missing(self):
        self.assertEqual(self.check_site('<p>Help</p>
<a href="/help/">'), [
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
