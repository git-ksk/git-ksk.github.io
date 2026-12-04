#!/usr/bin/env python3
"""Validate discovery sitemap and privacy-preserving outbound referrer settings."""
from pathlib import Path
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://git-ksk.github.io"
PAGES = ("/", "/karupic/photo-under-500kb/", "/karumovie/video-under-50mb/")
IDS = {"6813254279", "6821231591", "6826414935"}
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = []
        self.robots = []
        self.links = []
    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical.append(attrs.get("href"))
        if tag == "meta" and attrs.get("name", "").lower() == "robots":
            self.robots.append(attrs.get("content", "").lower())
        if tag == "a":
            self.links.append(attrs)

robots = (ROOT / "robots.txt").read_text()
assert "Sitemap: " + HOST + "/sitemap.xml" in robots
assert not any(line.lower().startswith("disallow:") for line in robots.splitlines())
tree = ET.parse(ROOT / "sitemap.xml")
urls = [node.text for node in tree.findall("s:url/s:loc", NS)]
assert urls == [HOST + p for p in PAGES]
count = 0
for path in PAGES:
    page = Page()
    page.feed((ROOT / path.lstrip("/") / "index.html").read_text())
    assert page.canonical == [HOST + path], path
    assert all("noindex" not in value for value in page.robots), path
    for link in page.links:
        url = urlsplit(link.get("href", ""))
        if url.hostname != "apps.apple.com" or not any(url.path.endswith("/id"+i) for i in IDS):
            continue
        assert link.get("referrerpolicy") == "strict-origin-when-cross-origin", (path, link)
        assert "noreferrer" not in link.get("rel", "").split(), (path, link)
        if link.get("target") == "_blank":
            assert "noopener" in link.get("rel", "").split(), (path, link)
        assert not url.query, "No unverified campaign tokens"
        count += 1
assert count >= 6
print(f"Discovery PASS: {len(urls)} canonical indexable pages, {count} outbound links; no crawl block")
