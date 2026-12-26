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

    def test_cli_summary_counts(self):
        import json
        import subprocess
        import sys

        cli = Path(__file__).with_name("linkcheck.py")
        for pages in (1, 2):
            for issues in (0, 1, 2):
                with self.subTest(pages=pages, issues=issues), tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    links = "".join(f'<a href="missing-{i}.html">link</a>' for i in range(issues))
                    (root / "index.html").write_text(links, encoding="utf-8")
                    if pages == 2:
                        (root / "other.html").write_text("<p>Other</p>", encoding="utf-8")
                    cmd = [sys.executable, str(cli), folder]
                    expected_code = int(bool(issues))
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    self.assertEqual(result.returncode, expected_code)
                    self.assertEqual(result.stderr, "")
                    page_word = "page" if pages == 1 else "pages"
                    issue_word = "issue" if issues == 1 else "issues"
                    self.assertEqual(result.stdout.splitlines()[-1],
                                     f"{pages} {page_word} checked, {issues} {issue_word}")

                    result = subprocess.run(cmd + ["--json"], capture_output=True, text=True)
                    self.assertEqual(result.returncode, expected_code)
                    self.assertEqual(result.stderr, "")
                    self.assertEqual(json.loads(result.stdout), {
                        "pages": pages,
                        "issues": [dict(file="index.html", line=1,
                                        link=f"missing-{i}.html", reason="missing file")
                                   for i in range(issues)],
                    })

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
