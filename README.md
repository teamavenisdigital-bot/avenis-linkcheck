# Avenis LinkCheck

Catch broken internal links in a static website before deployment. Run it on a local build, even if the site is still private. It reads HTML from disk and makes no network requests.

## Quick start

Use Python 3.10 or newer. No packages or API keys are required. Replace `dist` with the folder containing your built site.

    python linkcheck.py dist
    python linkcheck.py dist --json

If a pricing link points to a section that was renamed, the report tells you where to edit the link. Example output follows.

    index.html:18  missing anchor  '/services/#pricing'
    services/index.html:22  missing file  '/logo.svg'
    2 pages checked, 2 issues

Exit codes are **0** for a clean scan, **1** for link issues and **2** for an input error such as an empty build. Run the command after your build in CI to stop deployment on errors.

## Coverage

- Checks local href, src and poster references in UTF-8 HTML, including relative links, encoded spaces and query strings.
- Matches paths case-sensitively, even on Windows. Checks HTML fragments against IDs and named anchors.
- Assumes a domain-root deployment with directory index.html pages. Absolute URLs and protocol-relative URLs are skipped.
- Does not execute JavaScript, parse CSS or srcset, or simulate server redirects, custom rewrites or client-side routes. These may require manual review.

## Contributing

Run python -m unittest -v from the repository root. For a bug report, include a minimal HTML example, the folder layout and the expected result. Please remove private client data.

MIT licensed.
