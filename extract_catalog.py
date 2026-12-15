"""
Extract all lecture metadata and Rumble video URLs from ahmadjibril.org.

Zero AI credits required. Outputs:
  - lectures_catalog.csv
  - lectures_catalog.json
"""

from __future__ import annotations

import concurrent.futures
import csv
import html as html_lib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

SITEMAP_URL = "https://ahmadjibril.org/sitemap.xml"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
MAX_WORKERS = 1
REQUEST_DELAY_SEC = 0.5

RUMBLE_RE = re.compile(r'https://rumble\.com/[^\s"\'<>]+')
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S | re.I)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
TAG_STRIP_RE = re.compile(r"<[^>]+>")


def fetch_text(url: str, timeout: int = 20, retries: int = 5) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    for attempt in range(retries):
        try:
            time.sleep(REQUEST_DELAY_SEC)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < retries - 1:
                retry_after = exc.headers.get("Retry-After")
                wait_s = float(retry_after) if (retry_after and retry_after.isdigit()) else 5.0 * (2**attempt)
                time.sleep(wait_s)
                continue
            raise
    raise RuntimeError(f"Failed to fetch {url}")


def get_lecture_urls_from_sitemap(sitemap_url: str = SITEMAP_URL) -> list[str]:
    xml_text = fetch_text(sitemap_url)
    root = ET.fromstring(xml_text)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls: list[str] = []
    for loc in root.findall(".//sm:url/sm:loc", ns):
        url = (loc.text or "").strip()
        if "/lectures/" in url and not url.rstrip("/").endswith("/lectures"):
            parsed = urllib.parse.urlparse(url)
            normalized = f"https://ahmadjibril.org{parsed.path}"
            urls.append(normalized)
    return sorted(set(urls))


def parse_lecture_page(url: str) -> dict[str, Any]:
    slug = url.rstrip("/").split("/")[-1]
    try:
        html = fetch_text(url)
    except Exception as exc:
        return {
            "slug": slug,
            "url": url,
            "title": "",
            "rumble_url": "",
            "has_video": False,
            "error": str(exc),
        }

    title_match = H1_RE.search(html) or TITLE_RE.search(html)
    title = ""
    if title_match:
        title = TAG_STRIP_RE.sub("", title_match.group(1)).strip()
        title = html_lib.unescape(re.sub(r"\s+", " ", title))
        title = re.sub(r"\s*\|\s*Shaykh Ahmad Musa Jibril.*$", "", title)

    rumble_matches = RUMBLE_RE.findall(html)
    rumble_url = html_lib.unescape(rumble_matches[0]) if rumble_matches else ""

    return {
        "slug": slug,
        "url": url,
        "title": title,
        "rumble_url": rumble_url,
        "has_video": bool(rumble_url),
        "error": "",
    }


def main() -> int:
    out_dir = Path(__file__).resolve().parent
    print(f"Fetching sitemap: {SITEMAP_URL}")
    lecture_urls = get_lecture_urls_from_sitemap()
    print(f"Found {len(lecture_urls)} /lectures/<slug> URLs. Extracting Rumble links...")

    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        for idx, item in enumerate(pool.map(parse_lecture_page, lecture_urls), start=1):
            results.append(item)
            if idx % 50 == 0 or idx == len(lecture_urls):
                print(f"  Processed {idx}/{len(lecture_urls)}")

    videos_only = [r for r in results if r["has_video"]]
    series_pages = [r for r in results if not r["has_video"] and not r["error"]]
    errors = [r for r in results if r["error"]]

    json_path = out_dir / "lectures_catalog.json"
    csv_path = out_dir / "lectures_catalog.csv"

    json_path.write_text(json.dumps(videos_only, indent=2, ensure_ascii=False), encoding="utf-8")

    fieldnames = ["slug", "title", "url", "rumble_url"]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in videos_only:
            writer.writerow({k: row[k] for k in fieldnames})

    print("\nDone!")
    print(f"  Playable Rumble videos : {len(videos_only)}")
    print(f"  Series landing pages   : {len(series_pages)}")
    print(f"  Errors                 : {len(errors)}")
    print(f"  Saved JSON             : {json_path}")
    print(f"  Saved CSV              : {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
