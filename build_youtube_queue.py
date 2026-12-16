"""
Build master_queue.json from @Global_Message YouTube playlists using yt-dlp,
prioritizing Wave 1 (Tawheed Series) and filtering to Shaykh Ahmad Musa Jibril (>= 180s).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

YOUTUBE_PLAYLISTS = [
    ("Wave 1 - Tawheed Series (YouTube)", "PLGwMWxF_hQ692YBBcDKn9YGXbh7Uoqhzr"),
    ("Wave 1 - Usool Ath-Thalatha (YouTube)", "PLGwMWxF_hQ69XWh--miNdan9Jj98f8NGL"),
    ("Wave 2 - Kitab At-Tawheed (YouTube)", "PLGwMWxF_hQ6-njsjb-FZERcd2tyaHxQ7K"),
    ("Wave 3 - Ghuraba Series (YouTube)", "PLGwMWxF_hQ6_dtPGV2oFREr_Q-f1x4Uce"),
    ("Wave 4 - Legends Of Islam (YouTube)", "PLGwMWxF_hQ688i4waGvVoV8Xi8-wtX-N7"),
    ("Wave 5 - Wala & Bara (YouTube)", "PLGwMWxF_hQ695ScP6vNij0waJFZq_aYac"),
    ("Wave 6 - Ummah (YouTube)", "PLGwMWxF_hQ6_4MWVlpBTDfIGTWSsRS5Mi"),
    ("Wave 7 - Dawah (YouTube)", "PLGwMWxF_hQ68qYgLDqL0umx4xA-QRf5Cf"),
    ("Wave 8 - Furu Al-Fiqh (YouTube)", "PLGwMWxF_hQ68_x32acwBkidgWSMNYY5L4"),
    ("Wave 9 - Ramadan (YouTube)", "PLGwMWxF_hQ6_Z-haqEuXWaqwd1V2YvEy6"),
    ("Wave 10 - Allah (YouTube)", "PLGwMWxF_hQ68vxXHocO9AOjc16O37ck39"),
    ("Wave 11 - The Major Signs (YouTube)", "PLGwMWxF_hQ6_oLWCMmp_WKf_5Ur-tMWzb"),
    ("Wave 12 - Hijrah (YouTube)", "PLGwMWxF_hQ6-RwCVot4x0-pfbGA5AhtP2"),
]

NON_JIBRIL_MARKERS = (
    "ali at-timimi",
    "ali al-timimi",
    "abu hamza",
    "riyadul haqq",
    "omar bakri",
    "yusuf mullan",
    "double down news",
    "[deleted video]",
    "[private video]",
)


def fetch_playlist_ytdlp(playlist_id: str) -> list[dict[str, Any]]:
    url = f"https://www.youtube.com/playlist?list={playlist_id}"
    res = subprocess.run(
        [sys.executable, "-m", "yt_dlp", "--flat-playlist", "--dump-single-json", "--no-warnings", url],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(res.stdout)
    return info.get("entries") or []


def main() -> None:
    root = Path(__file__).resolve().parent
    seen_ids: set[str] = set()
    queue: list[dict[str, Any]] = []

    for wave_name, pl_id in YOUTUBE_PLAYLISTS:
        entries = fetch_playlist_ytdlp(pl_id)
        kept = 0
        for e in entries:
            vid = e.get("id") or ""
            title = (e.get("title") or "").strip()
            dur = int(e.get("duration") or 0)
            if not vid or not title or vid in seen_ids:
                continue
            if dur and dur < 180:
                continue
            low = title.lower()
            if any(m in low for m in NON_JIBRIL_MARKERS):
                continue
            seen_ids.add(vid)
            kept += 1
            queue.append(
                {
                    "serial": len(queue) + 1,
                    "id": vid,
                    "title": title,
                    "duration_sec": dur,
                    "source_type": "youtube",
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "playlist_id": pl_id,
                    "wave": wave_name,
                }
            )
        print(f"{wave_name}: {kept} eligible videos (from {len(entries)} listed)")

    out_path = root / "master_queue.json"
    out_path.write_text(json.dumps(queue, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {len(queue)} YouTube lectures to {out_path}")


if __name__ == "__main__":
    main()
