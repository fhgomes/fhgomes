#!/usr/bin/env python3
"""Render the latest blog posts into the generated block of README.md.

Reads the public RSS feed of blog.fhgomes.com (standard library only).
  --check  exit 1 if README.md is out of date (no write)

If the feed cannot be read or has no items, README.md is left as it is: a
network hiccup never empties the list.
"""
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEED = "https://blog.fhgomes.com/rss/"
START = "<!-- BLOG:START (generated from the blog feed, do not edit by hand) -->"
END = "<!-- BLOG:END -->"
MAX_POSTS = 6
TIMEOUT_SECONDS = 20


def fetch(url=FEED):
    request = urllib.request.Request(url, headers={"User-Agent": "fhgomes-profile-readme"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read()


def posts(feed_xml, limit=MAX_POSTS):
    items = []
    for item in ET.fromstring(feed_xml).iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        published = item.findtext("pubDate")
        if not title or not link or not published:
            continue
        items.append((parsedate_to_datetime(published), title, link))
    items.sort(reverse=True)
    return items[:limit]


def render(items):
    lines = []
    for published, title, link in items:
        safe_title = title.replace("[", "(").replace("]", ")")
        lines.append(f"* **{published.strftime('%b %d, %Y')}:** [{safe_title}]({link})")
    return "\n".join(lines) + "\n"


def main():
    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    try:
        items = posts(fetch())
    except Exception as error:  # noqa: BLE001 - any feed problem keeps the current list
        print(f"feed not readable, README.md left as it is: {error}")
        return 0
    if not items:
        print("feed has no posts, README.md left as it is")
        return 0
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    new = f"{head}{START}\n{render(items)}{END}{tail}"
    if "--check" in sys.argv:
        return 0 if new == readme else 1
    if new != readme:
        readme_path.write_text(new, encoding="utf-8")
        print("README.md updated")
    else:
        print("README.md already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
