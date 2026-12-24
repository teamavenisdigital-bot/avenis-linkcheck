"""Offline link checks for a static site served from the domain root."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.anchors = set()
        self.links = []
        self.base = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        self.anchors.add(fields.get("id"))
        if tag == "a":
            self.anchors.add(fields.get("name"))
        if tag == "base" and self.base is None:
            self.base = fields.get("href")
        for key in ("src", "href", "poster"):
            if tag != "base" and fields.get(key):
                self.links.append((self.getpos()[0], fields[key].strip()))


def audit(root):
    files = {p.relative_to(root).as_posix(): p for p in root.rglob("*")
             if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve())}
    pages = {name: Page(path.read_text(encoding="utf-8-sig"))
             for name, path in sorted(files.items()) if name.lower().endswith((".html", ".htm"))}
    issues = []
    for name, page in pages.items():
        for line, ref in page.links:
            try:
                base = urljoin("/" + quote(name), page.base or "")
                url = urlsplit(urljoin(base, ref))
                if url.scheme or url.netloc:
                    continue
                target = unquote(url.path).lstrip("/")
                if not target or target.endswith("/"):
                    target += "index.html"
                elif target not in files and target + "/index.html" in files:
                    target += "/index.html"
                if target not in files:
                    reason = "missing file"
                elif (target in pages and url.fragment and
                      unquote(url.fragment) not in pages[target].anchors and
                      url.fragment.lower() != "top"):
                    reason = "missing anchor"
                else:
                    continue
            except ValueError:
                reason = "invalid URL"
            issues.append(dict(file=name, line=line, link=ref, reason=reason))
    return dict(pages=len(pages), issues=issues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = audit(args.directory.resolve())
    except (OSError, UnicodeError) as error:
        parser.error(str(error))
    if not report["pages"]:
        parser.error("No HTML pages found. Check your build directory.")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for item in report["issues"]:
            print("{file}:{line}  {reason}  {link!r}".format(**item))
        print(f"{report['pages']} pages checked, {len(report['issues'])} issues")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
