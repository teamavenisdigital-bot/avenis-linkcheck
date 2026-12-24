"""Offline link checks for a static site including subdirectory deployments."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit


def candidates(value):
    """Read srcset URLs without splitting commas inside data URLs."""
    while value:
        parts = value.lstrip(", \t\n\r\f").split(None, 1)
        if not parts:
            return
        url = parts[0]
        value = parts[1] if len(parts) > 1 else ""
        yield url.rstrip(",")
        if not url.endswith(","):
            # Skip the density or width descriptor.
            value = value.partition(",")[2]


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
        if tag in ("img", "source", "link"):
            key = "imagesrcset" if tag == "link" else "srcset"
            for url in candidates(fields.get(key) or ""):
                self.links.append((self.getpos()[0], url))
        for key in ("src", "href", "poster"):
            if tag != "base" and fields.get(key):
                self.links.append((self.getpos()[0], fields[key].strip()))


def origin_key(url):
    """Return the HTTP(S) origin as scheme, hostname and effective port."""
    if url.scheme not in ("http", "https") or not url.hostname:
        return None
    port = url.port
    if port is None:
        port = 443 if url.scheme == "https" else 80
    return url.scheme, url.hostname, port


def parse_origin(value):
    """Validate the optional deployment origin (not a full site URL)."""
    try:
        url = urlsplit(value)
        key = origin_key(url)
        if (key is None or url.path not in ("", "/") or
                any(c in value for c in "?#\\") or
                any(c.isspace() or ord(c) < 32 for c in value) or
                url.username is not None or url.password is not None):
            raise ValueError
    except ValueError:
        raise ValueError("Use an HTTP(S) origin such as https://example.org") from None
    return url.scheme + "://" + url.netloc, key


def audit(root, base_path="/", *, origin=None):
    if not base_path.startswith("/") or any(c in base_path for c in "?#%\\") or any(
        part in (".", "..") for part in base_path.split("/")
    ):
        raise ValueError("Use a plain absolute path such as /docs/")
    prefix = "/" + "/".join(filter(None, base_path.split("/")))
    prefix = prefix.rstrip("/") + "/"
    origin_url, expected_origin = parse_origin(origin) if origin is not None else ("", None)
    files = {p.relative_to(root).as_posix(): p for p in root.rglob("*")
             if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve())}
    pages = {name: Page(path.read_text(encoding="utf-8-sig"))
             for name, path in sorted(files.items()) if name.lower().endswith((".html", ".htm"))}
    issues = []
    for name, page in pages.items():
        for line, ref in page.links:
            try:
                base = urljoin(origin_url + quote(prefix + name), page.base or "")
                url = urlsplit(urljoin(base, ref))
                if expected_origin is None:
                    if url.scheme or url.netloc:
                        continue
                elif origin_key(url) != expected_origin:
                    continue
                path = unquote(url.path)
                if path == prefix.rstrip("/"):
                    path = prefix
                if not path.startswith(prefix):
                    continue  # Another site on the same host.
                target = path[len(prefix):]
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
    parser.add_argument("--base-path", default="/", help="Deployment prefix, e.g. /docs/")
    parser.add_argument("--origin", help="Check absolute URLs on this HTTP(S) origin, e.g. https://example.org")
    args = parser.parse_args()
    try:
        report = audit(args.directory.resolve(), args.base_path, origin=args.origin)
    except (OSError, ValueError) as error:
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
