"""
Stage 3: Render approved cuts from cuts.json into clean 1080x1920 vertical reels
at natural 1.0x pace with crisp captions and zero distracting FX.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from context_guard import build_hormozi_ass

ROOT = Path(__file__).resolve().parent
WORK_DIR = Path(tempfile.gettempdir()) / "dawah_work"
TRANSCRIPTS_DIR = ROOT / "transcripts"
OUTPUTS_DIR = ROOT / "outputs"
SPEED_FACTOR = 1.0


def get_cookies_args() -> list[str]:
    yt_cookies = os.environ.get("YT_COOKIES", "").strip()
    if yt_cookies:
        cf = Path(tempfile.gettempdir()) / "yt_cookies.txt"
        cf.write_text(yt_cookies, encoding="utf-8")
        return ["--cookies", str(cf)]
    return []


def download_video_720p(url: str, dest_dir: Path) -> Path:
    out_tmpl = str(dest_dir / "source.%(ext)s")
    cookie_args = get_cookies_args()
    fmt = "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]/best"

    yt_cmd = [sys.executable, "-m", "yt_dlp"]
    attempts = [
        [
            *yt_cmd,
            "--no-warnings",
            "--extractor-args",
            "youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416",
            *cookie_args,
            "-f",
            fmt,
            "--merge-output-format",
            "mp4",
            "-o",
            out_tmpl,
            url,
        ],
        [
            *yt_cmd,
            "--no-warnings",
            "--extractor-args",
            "youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416",
            "-f",
            fmt,
            "--merge-output-format",
            "mp4",
            "-o",
            out_tmpl,
            url,
        ],
        [*yt_cmd, "--no-warnings", "--impersonate", "chrome", *cookie_args, "-f", fmt, "--merge-output-format", "mp4", "-o", out_tmpl, url],
    ]
    last_err = ""
    for cmd in attempts:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            break
        last_err = res.stderr[-1000:]
    else:
        raise RuntimeError(f"yt-dlp video download failed:\n{last_err}")
    files = list(dest_dir.glob("source.*"))
    if not files:
        raise FileNotFoundError("No video file downloaded")
    return files[0]


def render_clip(
    video_path: Path,
    start: float,
    end: float,
    ass_path: Path,
    out_path: Path,
    speed: float = SPEED_FACTOR,
) -> None:
    vf = (
        f"setpts=(PTS-STARTPTS)/{speed},"
        "split[bg][fg];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:10[bgb];"
        "[fg]scale=1080:-2:force_original_aspect_ratio=decrease[fgb];"
        "[bgb][fgb]overlay=(W-w)/2:(H-h)/2,"
        f"ass={ass_path.name},fps=30"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{start:.2f}",
        "-to",
        f"{end:.2f}",
        "-i",
        str(video_path.resolve()),
        "-filter_complex",
        vf,
        "-af",
        f"atempo={speed}",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(out_path.resolve()),
    ]
    subprocess.run(cmd, cwd=str(ass_path.parent), check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cuts", default="cuts.json")
    parser.add_argument("--speed", type=float, default=SPEED_FACTOR)
    args = parser.parse_args()

    cuts_path = ROOT / args.cuts
    if not cuts_path.exists():
        raise FileNotFoundError(f"Missing {cuts_path}")

    cuts_data: list[dict[str, Any]] = json.loads(cuts_path.read_text(encoding="utf-8"))
    queue_by_serial = {
        x["serial"]: x
        for x in json.loads((ROOT / "master_queue.json").read_text(encoding="utf-8"))
    }

    ready_dir = OUTPUTS_DIR / "ready"
    review_dir = OUTPUTS_DIR / "needs_review"
    ready_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    manifest_path = OUTPUTS_DIR / "shorts_manifest.csv"
    manifest_exists = manifest_path.exists()

    with manifest_path.open("a", newline="", encoding="utf-8-sig") as mf:
        writer = csv.DictWriter(
            mf,
            fieldnames=[
                "file",
                "folder",
                "serial",
                "lecture_title",
                "clip_title",
                "source_url",
                "start_sec",
                "end_sec",
                "duration_sec",
            ],
        )
        if not manifest_exists:
            writer.writeheader()

        for entry in cuts_data:
            serial = entry["serial"]
            item = queue_by_serial[serial]
            vid = item["id"]
            clips = entry.get("clips", [])
            if not clips:
                continue

            tr_json = TRANSCRIPTS_DIR / f"{serial:03d}_{vid}.json"
            if not tr_json.exists():
                print(f"[#{serial:03d}] Missing transcript {tr_json.name}, skipping.")
                continue
            segments = json.loads(tr_json.read_text(encoding="utf-8"))["segments"]

            job_dir = WORK_DIR / f"rd_{serial:03d}_{vid}"
            job_dir.mkdir(parents=True, exist_ok=True)
            print(f"\n=== Rendering [#{serial:03d}] {item['title']} ({len(clips)} reels) ===")
            try:
                src = download_video_720p(item["url"], job_dir)
                for idx, clip in enumerate(clips, start=1):
                    folder_name = clip.get("folder", "ready")
                    dest_dir = review_dir if folder_name == "needs_review" else ready_dir
                    safe_clip = re.sub(r"[^a-zA-Z0-9_-]+", "_", clip.get("title", f"clip_{idx}"))[:45].strip("_")
                    stem = f"{serial:03d}_{vid}_r{idx:02d}_{safe_clip}"
                    out_mp4 = dest_dir / f"{stem}.mp4"
                    out_txt = dest_dir / f"{stem}.txt"
                    if out_mp4.exists() and out_mp4.stat().st_size > 10000:
                        print(f"  [skip existing] {out_mp4.name}")
                        continue
                    ass_path = job_dir / f"clip_{idx}.ass"

                    attr = f"Shaykh Ahmad Musa Jibril | {item['title']}"
                    build_hormozi_ass(
                        segments,
                        float(clip["start"]),
                        float(clip["end"]),
                        args.speed,
                        ass_path,
                        attribution_line=attr,
                    )
                    render_clip(src, float(clip["start"]), float(clip["end"]), ass_path, out_mp4, args.speed)

                    snippet_text = " ".join(
                        s["text"]
                        for s in segments
                        if s["end"] > clip["start"] and s["start"] < clip["end"]
                    )
                    out_txt.write_text(
                        f"Lecture: #{serial:03d} {item['title']}\n"
                        f"Clip: {clip.get('title', '')}\n"
                        f"Source: {item['url']}\n"
                        f"Window: {clip['start']:.1f}s - {clip['end']:.1f}s\n\n"
                        f"{snippet_text}\n",
                        encoding="utf-8",
                    )
                    writer.writerow(
                        {
                            "file": out_mp4.name,
                            "folder": dest_dir.name,
                            "serial": serial,
                            "lecture_title": item["title"],
                            "clip_title": clip.get("title", ""),
                            "source_url": item["url"],
                            "start_sec": clip["start"],
                            "end_sec": clip["end"],
                            "duration_sec": round(float(clip["end"]) - float(clip["start"]), 1),
                        }
                    )
                    print(f"  [{dest_dir.name}] {out_mp4.name}")
            finally:
                shutil.rmtree(job_dir, ignore_errors=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
