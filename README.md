# Avenis LinkCheck

**Find broken links in a static site before deployment.** A missing high-resolution image can slip through a desktop preview. A filename that works on Windows can break on Linux. LinkCheck checks the built HTML and shows the source file and line for each problem.

[Report a bug](https://github.com/teamavenisdigital-bot/avenis-linkcheck/issues) · [Find a first contribution](https://github.com/teamavenisdigital-bot/avenis-linkcheck/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) · [Releases](https://github.com/teamavenisdigital-bot/avenis-linkcheck/releases)

## Try it in a minute

Use Python 3.10 or newer. Copy **linkcheck.py** into your project. It uses the standard library and makes no network requests. No account or package installation is required.

Save this as **demo/index.html** inside an empty demo folder.

    <h1 id="plans">Plans</h1>
    <a href="#prices">View plans</a>
    <img srcset="hero.jpg 1x, hero-large.jpg 2x" alt="Example">

Run **python linkcheck.py demo** from the parent directory. You should see three issues.

    index.html:2  missing anchor  '#prices'
    index.html:3  missing file  'hero.jpg'
    index.html:3  missing file  'hero-large.jpg'
    1 pages checked, 3 issues

Change #prices to #plans and supply the two images. Run the same command again to confirm a clean scan.

## Check a build

    python linkcheck.py dist
    python linkcheck.py dist --json
    python linkcheck.py dist --base-path /blog/ --json

For a site published under **/blog/**, the third command maps **/blog/about/** to **dist/about/index.html**. Paths outside the prefix are skipped. Use the default root when checking the entire domain.

    python linkcheck.py dist --base-path /blog/ --origin https://example.org

With `--origin`, absolute and protocol-relative URLs on that origin are checked
against local files too: `https://example.org/blog/about/#team` checks the
`team` anchor in `dist/about/index.html`. Other schemes, hosts, ports and
paths outside the deployment prefix are skipped. Include a port in the origin
if the site uses a non-default port; explicit default ports (443 for HTTPS,
80 for HTTP) match the implicit default. Do not include a path in `--origin`
(use `--base-path` for that). No network requests are made.

### GitHub Actions example

Copy linkcheck.py to your repository root. After the build, add these steps to a job that has checked out the site and generated dist.

    - uses: actions/setup-python@v7
      with:
        python-version: '3.12'
    - name: Check internal links
      run: python linkcheck.py dist --json

Exit codes are **0** for a clean scan, **1** for link issues and **2** for an input error such as an empty build. JSON reports include a page count and an issues array with file, line, link and reason.

## Coverage and limits

- Checks local href, src, poster, srcset and imagesrcset URLs in UTF-8 HTML. Supports directory indexes, encoded spaces, query strings, IDs and named anchors.
- Checks paths case-sensitively. By default, skips URLs with a scheme and protocol-relative URLs. Opt in to checking same-origin HTTP(S) URLs with `--origin`.
- Does not execute JavaScript, parse CSS, validate image descriptors or simulate custom server rewrites. Check dynamic routes separately.

## Contributing

1. Pick an [open issue](https://github.com/teamavenisdigital-bot/avenis-linkcheck/issues) or share a small, reproducible example. Mention the Python version, directory layout, command and expected result. Remove client details first.
2. Fork the repo, create a branch and run **python -m unittest -v** in the project root. Tests build temporary sites and need no network access.
3. For behavior changes, add a focused test in **test_linkcheck.py** and run the suite again. Open a pull request linking the issue and show the before and after output.

Tried it on a real build? A short report about your site generator, build size and any false positives helps guide future changes. Documentation fixes are welcome too.

[MIT license](LICENSE)
