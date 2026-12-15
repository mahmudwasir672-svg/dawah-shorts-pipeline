"""
Build master_queue.json from lectures_catalog.json with clean series ordering
(starting with Wave 1: The Tawheed Series #001-#037) and pre-run data fixes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

TAWHEED_PLAYLIST = "LAR0ZvW3qks"

# Exact curriculum order for The Tawheed Series (37 lectures)
TAWHEED_SLUG_ORDER = [
    "intro-bismallah-pt-i",
    "intro-bismallah-pt-ii",
    "intro-bismallah-pt-iii",
    "intro-bismallah-pt-iv",
    "intro-bismallah-pt-v",
    "intro-bismallah-pt-vi",
    "intro-bismallah-pt-vii",
    "intro-bismallah-pt-viii",
    "da-wah",
    "patience-pt-i",
    "patience-pt-ii",
    "surah-al-asr-pt-i",
    "surah-al-asr-pt-ii",
    "the-creator",
    "the-all-provider",
    "purpose-of-creation-submission",
    "obedience-consequence",
    "shirk-al-uluhiyyah-pt-i",
    "shirk-al-uluhiyyah-pt-ii",
    "wala-bara-pt-i",
    "wala-bara-pt-ii",
    "wala-bara-pt-iii",
    "types-of-guidance-al-hanifiyyah",
    "worshipping-allah-alone",
    "sincerity",
    "worship",
    "the-greatest-matter-tawheed-pt-i",
    "the-greatest-matter-tawheed-pt-ii",
    "the-greatest-matter-tawheed-pt-iii",
    "the-greatest-matter-tawheed-pt-iv",
    "dua",
    "fear",
    "hope-reliance",
    "raghbah-rahbah-khushu",
    "inabah-khashyah",
    "isti-anah",
    "istighatha-isti-adhah",
]


def clean_rumble_url(url: str) -> str:
    # Fix concatenated URL on 13-explanation-of-furu-al-fiqh
    if "https://rumble.com/" in url[10:]:
        first_end = url.find("https://rumble.com/", 10)
        url = url[:first_end].strip()
    return url


def extract_playlist_id(url: str) -> str:
    m = re.search(r"playlist_id=([A-Za-z0-9_-]+)", url)
    return m.group(1) if m else ""


def extract_rumble_id(url: str) -> str:
    m = re.search(r"rumble\.com/(v[a-z0-9]+)-", url)
    return m.group(1) if m else ""


def main() -> None:
    root = Path(__file__).resolve().parent
    raw: list[dict[str, Any]] = json.loads(
        (root / "lectures_catalog.json").read_text(encoding="utf-8")
    )

    seen_rids: set[str] = set()
    cleaned: list[dict[str, Any]] = []
    for item in raw:
        url = clean_rumble_url(item["rumble_url"])
        rid = extract_rumble_id(url) or item["slug"]
        # Deduplicate v5v0ohn (keep first occurrence in Ramadan Q&A)
        if rid in seen_rids:
            continue
        seen_rids.add(rid)
        pl = extract_playlist_id(url)
        if item["slug"] == "42-explanation-of-furu-al-fiqh":
            pl = "SkvRBxSmVtQ"
        cleaned.append(
            {
                "id": rid,
                "slug": item["slug"],
                "title": item["title"],
                "source_type": "rumble",
                "url": url,
                "page_url": item["url"],
                "playlist_id": pl,
            }
        )

    tawheed_items = [x for x in cleaned if x["playlist_id"] == TAWHEED_PLAYLIST]
    order_map = {slug: i for i, slug in enumerate(TAWHEED_SLUG_ORDER)}
    tawheed_items.sort(key=lambda x: order_map.get(x["slug"], 999))

    rest_items = [x for x in cleaned if x["playlist_id"] != TAWHEED_PLAYLIST]
    ordered = tawheed_items + rest_items

    queue = []
    for idx, item in enumerate(ordered, start=1):
        entry = dict(item)
        entry["serial"] = idx
        entry["wave"] = "Wave 1 - Tawheed Series" if item["playlist_id"] == TAWHEED_PLAYLIST else "Archive"
        queue.append(entry)

    out_path = root / "master_queue.json"
    out_path.write_text(json.dumps(queue, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Built master_queue.json with {len(queue)} unique lectures.")
    print(f"Wave 1 (Tawheed Series): {len(tawheed_items)} lectures (#001-#{len(tawheed_items):03d})")
    for x in queue[:8]:
        print(f"  #{x['serial']:03d} [{x['id']}] {x['title']}")


if __name__ == "__main__":
    main()
