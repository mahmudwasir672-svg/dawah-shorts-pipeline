"""
Stage 1: Download audio-only in /tmp, transcribe with word timestamps via faster-whisper,
save transcripts/<serial>_<id>.json + .txt, and delete /tmp media immediately.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parent
WORK_DIR = Path(tempfile.gettempdir()) / "dawah_work"
TRANSCRIPTS_DIR = ROOT / "transcripts"
CHUNK_SEC = 1500  # 25 minutes per chunk for safe CPU/RAM bounds


def get_cookies_args() -> list[str]:
    yt_cookies = os.environ.get("YT_COOKIES", "").strip()
    if yt_cookies:
        cf = Path(tempfile.gettempdir()) / "yt_cookies.txt"
        cf.write_text(yt_cookies, encoding="utf-8")
        return ["--cookies", str(cf)]
    return []


def get_duration(wav_path: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(wav_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip() or 0)


def download_audio_wav(url: str, dest_dir: Path) -> Path:
    raw_tmpl = str(dest_dir / "audio.%(ext)s")
    cookie_args = get_cookies_args()

    yt_cmd = [sys.executable, "-m", "yt_dlp"]
    attempts = [
        [
            *yt_cmd,
            "--no-warnings",
            "--extractor-args",
            "youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416",
            *cookie_args,
            "-f",
            "bestaudio/best",
            "-o",
            raw_tmpl,
            url,
        ],
        [
            *yt_cmd,
            "--no-warnings",
            "--extractor-args",
            "youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416",
            "-f",
            "bestaudio/best",
            "-o",
            raw_tmpl,
            url,
        ],
        [
            *yt_cmd,
            "--no-warnings",
            *cookie_args,
            "--extractor-args",
            "youtube:player_client=android_vr,tv_simply,web",
            "-f",
            "bestaudio/best",
            "-o",
            raw_tmpl,
            url,
        ],
        [*yt_cmd, "--no-warnings", "--impersonate", "chrome", *cookie_args, "-f", "bestaudio/best", "-o", raw_tmpl, url],
    ]
    last_err = ""
    for cmd in attempts:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            break
        last_err = res.stderr[-1000:]
    else:
        raise RuntimeError(f"yt-dlp audio download failed (cookies={bool(cookie_args)}):\n{last_err}")

    files = list(dest_dir.glob("audio.*"))
    if not files:
        raise FileNotFoundError("No audio file downloaded")

    wav_path = dest_dir / "audio_16k.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(files[0]),
            "-ac",
            "1",
            "-ar",
            "16000",
            str(wav_path),
        ],
        capture_output=True,
        check=True,
    )
    return wav_path


def load_wav_float32(wav_path: Path) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
    return pcm.astype(np.float32) / 32768.0


def transcribe_wav_chunked(wav_path: Path, model: WhisperModel) -> list[dict[str, Any]]:
    audio = load_wav_float32(wav_path)
    sample_rate = 16000
    chunk_samples = CHUNK_SEC * sample_rate
    all_segments: list[dict[str, Any]] = []

    for start_idx in range(0, len(audio), chunk_samples):
        chunk = audio[start_idx : start_idx + chunk_samples]
        offset = start_idx / sample_rate
        segs, _ = model.transcribe(
            chunk,
            word_timestamps=True,
            vad_filter=True,
        )
        for seg in segs:
            words = [
                {
                    "word": w.word.strip(),
                    "start": round(float(w.start) + offset, 3),
                    "end": round(float(w.end) + offset, 3),
                }
                for w in (seg.words or [])
                if w.word.strip()
            ]
            all_segments.append(
                {
                    "start": round(float(seg.start) + offset, 3),
                    "end": round(float(seg.end) + offset, 3),
                    "text": seg.text.strip(),
                    "words": words,
                }
            )

    return all_segments


def fmt_mmss(sec: float) -> str:
    m = int(sec // 60)
    s = int(sec % 60)
    return f"{m:02d}:{s:02d}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=8)
    parser.add_argument("--model", default="small.en")
    args = parser.parse_args()

    TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    queue: list[dict[str, Any]] = json.loads(
        (ROOT / "master_queue.json").read_text(encoding="utf-8")
    )
    targets = [x for x in queue if args.start <= x["serial"] <= args.end]
    print(f"Transcribing {len(targets)} lectures (#{args.start:03d}-#{args.end:03d}) using {args.model}...")

    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    log_lines: list[str] = []
    succeeded = 0

    for item in targets:
        serial = item["serial"]
        vid = item["id"]
        out_json = TRANSCRIPTS_DIR / f"{serial:03d}_{vid}.json"
        out_txt = TRANSCRIPTS_DIR / f"{serial:03d}_{vid}.txt"
        if out_json.exists() and out_txt.exists():
            print(f"[#{serial:03d}] Already transcribed: {item['title']}")
            succeeded += 1
            continue

        job_dir = WORK_DIR / f"tr_{serial:03d}_{vid}"
        job_dir.mkdir(parents=True, exist_ok=True)
        print(f"\n=== [#{serial:03d}] {item['title']} ===")
        try:
            wav = download_audio_wav(item["url"], job_dir)
            dur = get_duration(wav)
            print(f"  Audio duration: {dur/60:.1f} min. Running faster-whisper...")
            segments = transcribe_wav_chunked(wav, model)
            payload = {
                "serial": serial,
                "id": vid,
                "title": item["title"],
                "url": item["url"],
                "duration_sec": round(dur, 2),
                "segments": segments,
            }
            out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

            lines = [
                f"# #{serial:03d} | {item['title']}",
                f"# URL: {item['url']}",
                f"# Duration: {dur/60:.1f} min",
                "",
            ]
            for s in segments:
                lines.append(f"[{fmt_mmss(s['start'])} - {fmt_mmss(s['end'])}] {s['text']}")
            out_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(f"  Saved {out_json.name} ({len(segments)} segments)")
            log_lines.append(f"OK #{serial:03d} ({vid}): {len(segments)} segments")
            succeeded += 1
        except Exception as exc:
            msg = f"ERROR #{serial:03d} ({vid}): {exc}"
            print(f"  [{msg}]")
            log_lines.append(msg)
        finally:
            shutil.rmtree(job_dir, ignore_errors=True)

    (TRANSCRIPTS_DIR / "batch_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return 0 if succeeded > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
