#!/usr/bin/env python3
"""Check the gateway's redirect script and HTML fallbacks offline."""

from __future__ import annotations

import subprocess
import sys
from html.parser import HTMLParser
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = "https://wangrui92.vercel.app"
ROUTES = {
    "index.html": "/",
    "en/index.html": "/en/",
    "zh/index.html": "/zh/",
    "en/cv/index.html": "/en/cv/",
    "zh/cv/index.html": "/zh/cv/",
    "404.html": "/",
}


class Gateway(HTMLParser):
    """Keep every declaration so a later valid tag cannot mask a broken one."""

    def __init__(self):
        super().__init__()
        self.robots = []
        self.refresh = []
        self.canonical = []
        self.links = []
        self.label = ""
        self.scripts = []
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if len(values) != len(attrs):
            self.errors.append(f"line {self.getpos()[0]}: duplicate attribute on <{tag}>")
        if tag == "meta":
            if values.keys() == {"name", "content"} and values["name"] == "robots":
                self.robots.append(values.get("content"))
            elif (
                values.keys() == {"http-equiv", "content"}
                and (values["http-equiv"] or "").lower() == "refresh"
            ):
                self.refresh.append(values.get("content"))
            elif values != {"charset": "utf-8"}:
                self.errors.append("unexpected metadata")
            return
        if tag == "link":
            if values.keys() != {"rel", "href"} or values.get("rel") != "canonical":
                self.errors.append("unexpected link relation")
            self.canonical.append(values.get("href"))
            return
        self.stack.append(tag)
        if tag == "a":
            self.links.append(values.get("href"))
        elif tag == "script":
            self.scripts.append("")
        elif tag not in {"html", "head", "title", "body", "p"}:
            self.errors.append(f"unexpected <{tag}> in redirect page")
        allowed = {"html": {"lang"}, "a": {"href"}}
        if values.keys() - allowed.get(tag, set()):
            self.errors.append(f"unexpected attributes on <{tag}>")

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            self.errors.append(f"unexpected </{tag}>")

    def handle_data(self, data):
        if self.stack and self.stack[-1] == "a":
            self.label += data
        if self.stack and self.stack[-1] == "script":
            self.scripts[-1] += data


def check_page(path: str, source: str) -> list[str]:
    page = Gateway()
    page.feed(source)
    page.close()
    errors = page.errors
    target = CANONICAL + ROUTES[path]
    if page.stack:
        errors.append(f"unclosed <{page.stack[-1]}>")
    if "mykcs.github.io" in source:
        errors.append("redirect directly to the canonical host")
    for label, actual, expected in (
        ("robots", page.robots, "noindex,follow"),
        ("refresh", page.refresh, f"0; url={target}"),
        ("canonical", page.canonical, target),
        ("fallback link", page.links, target),
    ):
        if actual != [expected]:
            errors.append(f"{label}: expected exactly one {expected!r}, found {len(actual)} declarations")
    if not page.label.strip():
        errors.append("fallback link needs visible text")

    # Check the whole function. Substrings also match commented statements,
    # dead branches and assignments that are overwritten before navigation.
    if len(page.scripts) != 1:
        errors.append("expected exactly one inline redirect script")
    else:
        root = path == "index.html"
        expected = [
            "(() => {",
            f"const target = new URL('{CANONICAL if root else target}');",
            *(["target.pathname = location.pathname;"] if root else []),
            "target.search = location.search;",
            "target.hash = location.hash;",
            "location.replace(target.href);",
            "})();",
        ]
        lines = [line.strip() for line in page.scripts[0].splitlines() if line.strip()]
        for number, (actual, wanted) in enumerate(zip_longest(lines, expected), 1):
            if actual != wanted:
                errors.append(f"script statement {number}: expected {wanted!r}")
                break
    return errors


def check_detector(source: str) -> list[str]:
    """Exercise known regressions on the real root page without changing files."""
    cases = [
        ("robots", "noindex,follow", "index,follow"),
        ("fallback link", f'<a href="{CANONICAL}/"', '<a href="/wrong"'),
        ("script", f"new URL('{CANONICAL}')", "new URL('https://example.invalid')"),
        ("script", "location.replace(target.href);", ""),
    ]
    errors = []
    for field, original, replacement in cases:
        broken = source.replace(original, replacement, 1)
        if broken == source:
            errors.append(f"self-test: fixture no longer matches {original!r}")
        elif not any(reason.startswith(field) for reason in check_page("index.html", broken)):
            errors.append(f"self-test: expected a {field} diagnostic after changing {original!r}")
    return errors


def main() -> int:
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "*.html"], cwd=ROOT)
    files = {name.decode() for name in tracked.split(b"\0") if name}
    if not files:
        print("FAIL: no tracked HTML routes", file=sys.stderr)
        return 1
    errors = []
    for path in sorted(files - ROUTES.keys()):
        errors.append(f"{path}: unexpected redirect route")
    for path in ROUTES:
        file = ROOT / path
        if path not in files or not file.is_file() or file.is_symlink():
            errors.append(f"{path}: expected a tracked regular file")
            continue
        source = file.read_text(encoding="utf-8")
        problems = check_page(path, source)
        if path == "index.html" and not problems:
            problems = check_detector(source)
        errors.extend(f"{path}: {reason}" for reason in problems)
    for error in errors:
        print(f"FAIL: {error}", file=sys.stderr)
    if errors:
        return 1
    print(f"PASS: {len(ROUTES)} tracked redirects and 4 negative cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
