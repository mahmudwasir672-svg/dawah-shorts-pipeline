"""
Anti-fitnah, context-preserving clip selector & ASS subtitle generator
for Islamic dawah lectures.
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path
from typing import Any

# Words that indicate a sentence is continuing from an unseen premise/condition.
DANGLING_STARTS = {
    "and", "but", "so", "because", "however", "therefore", "thus", "hence",
    "except", "unless", "or", "nor", "yet", "then", "also", "moreover",
    "furthermore", "meanwhile", "otherwise", "instead", "which", "who",
    "whom", "whose", "that", "these", "those", "they", "them", "their",
    "he", "him", "his", "she", "her", "it", "its", "this",
}

# Words near the end of a segment that signal an unfinished condition or exception.
INCOMPLETE_END_TOKENS = {
    "if", "unless", "except", "but", "however", "because", "since",
    "although", "though", "while", "when", "whereas", "meaning", "means",
    "namely", "including", "like", "such", "as", "or", "and", "to", "for",
    "with", "without", "of", "in", "on", "at", "that", "which", "who",
}

# Topics where missing a single condition/caveat can distort a Sharia ruling.
SENSITIVE_TOPICS = {
    "takfir", "kafir", "kuffar", "kufr", "shirk", "mushrik", "apostate",
    "riddah", "halal", "haram", "forbidden", "permissible", "jihad",
    "kill", "killing", "blood", "divorce", "talaq", "marriage", "nikah",
    "bidah", "innovator", "innovation", "munafiq", "hypocrite", "hypocrisy",
    "ruler", "rulers", "rebellion", "fatwa", "ruling", "cursed", "curse",
    "hellfire", "paradise", "jannah", "jahannam",
}

POWER_WORDS = {
    "allah", "quran", "sunnah", "tawheed", "islam", "muslim", "jannah",
    "hellfire", "prayer", "salah", "dua", "heart", "iman", "faith", "truth",
    "never", "always", "remember", "brother", "sister", "prophet", "muhammad",
    "shirk", "taqwa", "repent", "forgiveness", "sincerity", "ikhlas",
}


def _clean_tokens(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z']+", text.lower())


def is_clean_start(segments: list[dict[str, Any]], idx: int, min_pause_sec: float = 0.45) -> bool:
    """Return True if segment idx is a safe, non-dangling start point."""
    text = segments[idx]["text"].strip()
    tokens = _clean_tokens(text)
    if not tokens:
        return False
    if tokens[0] in DANGLING_STARTS:
        return False

    if idx == 0:
        return True

    prev_text = segments[idx - 1]["text"].strip()
    gap = segments[idx]["start"] - segments[idx - 1]["end"]
    prev_finished = prev_text.endswith((".", "!", "?"))
    return prev_finished or gap >= min_pause_sec


def is_clean_end(segments: list[dict[str, Any]], idx: int, min_pause_sec: float = 0.45) -> bool:
    """Return True if segment idx ends a complete thought without trailing caveats."""
    text = segments[idx]["text"].strip()
    if not text.endswith((".", "!")):
        # Ending on a question mark without the answer causes confusion/fitnah.
        return False

    tokens = _clean_tokens(text)
    if not tokens or tokens[-1] in INCOMPLETE_END_TOKENS:
        return False

    if idx + 1 < len(segments):
        next_tokens = _clean_tokens(segments[idx + 1]["text"])
        gap = segments[idx + 1]["start"] - segments[idx]["end"]
        # If the very next sentence starts with an exception/caveat without a clear pause, don't cut it off!
        if next_tokens and next_tokens[0] in {"except", "unless", "but", "however", "provided"} and gap < 1.2:
            return False

    return True


def detect_sensitive_hits(text: str) -> list[str]:
    tokens = set(_clean_tokens(text))
    return sorted(tokens & SENSITIVE_TOPICS)


def select_context_safe_clips(
    segments: list[dict[str, Any]],
    max_clips: int = 3,
    min_sec: float = 35.0,
    max_sec: float = 75.0,
    min_pause_sec: float = 0.45,
) -> list[dict[str, Any]]:
    """
    Select self-contained, non-overlapping clips that respect sentence & pause boundaries
    and flag sensitive fiqh/aqeedah topics for review or AI verification.
    """
    candidates: list[dict[str, Any]] = []
    n = len(segments)

    for i in range(n):
        if not is_clean_start(segments, i, min_pause_sec=min_pause_sec):
            continue

        start_t = float(segments[i]["start"])
        parts: list[str] = []

        for j in range(i, n):
            parts.append(segments[j]["text"].strip())
            end_t = float(segments[j]["end"])
            dur = end_t - start_t
            if dur > max_sec:
                break
            if dur < min_sec:
                continue

            if is_clean_end(segments, j, min_pause_sec=min_pause_sec):
                full_text = " ".join(parts)
                tokens = _clean_tokens(full_text)
                if len(tokens) < 40:
                    continue

                power_hits = sum(1 for t in tokens if t in POWER_WORDS)
                sensitive_hits = detect_sensitive_hits(full_text)

                # Sensitive rulings need extra breathing room so caveats aren't clipped.
                if sensitive_hits and dur < max(min_sec, 45.0):
                    continue

                gap_before = (
                    start_t - float(segments[i - 1]["end"]) if i > 0 else 1.0
                )
                gap_after = (
                    float(segments[j + 1]["start"]) - end_t if j + 1 < n else 1.0
                )
                wps = len(tokens) / max(dur, 1.0)
                score = (
                    wps * 2.0
                    + power_hits * 1.4
                    + min(gap_before, 1.5) * 2.0
                    + min(gap_after, 1.5) * 2.0
                )
                candidates.append(
                    {
                        "start": start_t,
                        "end": end_t,
                        "duration": round(dur, 2),
                        "score": round(score, 2),
                        "text": full_text,
                        "sensitive_topics": sensitive_hits,
                        "needs_review": bool(sensitive_hits),
                        "hook": "",
                    }
                )
                break

    candidates.sort(key=lambda c: c["score"], reverse=True)
    chosen: list[dict[str, Any]] = []
    for c in candidates:
        if all(c["end"] <= k["start"] or c["start"] >= k["end"] for k in chosen):
            chosen.append(c)
            if len(chosen) >= max_clips:
                break

    chosen.sort(key=lambda c: c["start"])
    return chosen


def verify_clips_with_gemini(
    segments: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
    api_key: str,
    lecture_title: str = "",
) -> list[dict[str, Any]]:
    """
    Optional ultra-low-cost text-only verification (~1 tiny call per lecture).
    Checks whether each candidate clip preserves Islamic context & caveats.
    """
    if not candidates or not api_key:
        return candidates

    full_transcript = "\n".join(
        f"[{s['start']:.1f}-{s['end']:.1f}] {s['text'].strip()}" for s in segments
    )
    clip_list = [
        {
            "id": idx,
            "start": c["start"],
            "end": c["end"],
            "text": c["text"],
        }
        for idx, c in enumerate(candidates)
    ]

    prompt = (
        "You are an Islamic content editor checking short video clips to prevent out-of-context fitnah.\n"
        f"Lecture title: {lecture_title}\n\n"
        "For each candidate clip below, inspect the surrounding transcript and verify:\n"
        "1. Does the clip start cleanly without missing a prior condition ('if/except/who')?\n"
        "2. Does the clip end with the complete ruling/lesson without cutting off an exception or caveat?\n"
        "3. Is the standalone meaning faithful to what the speaker actually taught?\n\n"
        "Return ONLY a JSON array with one object per clip: "
        '{"id": int, "safe": bool, "adjusted_start": float, "adjusted_end": float, '
        '"hook": "4-7 word respectful title", "reason": "short note"}.\n\n'
        f"CANDIDATES:\n{json.dumps(clip_list, ensure_ascii=False)}\n\n"
        f"FULL TRANSCRIPT:\n{full_transcript[:24000]}"
    )

    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1},
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    raw = data["candidates"][0]["content"]["parts"][0]["text"]
    match = re.search(r"\[.*\]", raw, re.S)
    if not match:
        return candidates

    verdicts = {v["id"]: v for v in json.loads(match.group(0))}
    verified: list[dict[str, Any]] = []
    for idx, c in enumerate(candidates):
        v = verdicts.get(idx)
        if not v:
            continue
        if not v.get("safe", False):
            continue
        updated = dict(c)
        updated["start"] = float(v.get("adjusted_start", c["start"]))
        updated["end"] = float(v.get("adjusted_end", c["end"]))
        updated["hook"] = str(v.get("hook", "")).strip()
        updated["ai_reason"] = str(v.get("reason", "")).strip()
        updated["needs_review"] = False
        verified.append(updated)
    return verified


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_hormozi_ass(
    segments: list[dict[str, Any]],
    clip_start: float,
    clip_end: float,
    speed: float,
    ass_path: Path,
    attribution_line: str = "",
) -> None:
    """Write word-by-word Hormozi-style ASS subtitles plus optional top attribution banner."""
    words: list[dict[str, Any]] = []
    for seg in segments:
        for w in seg.get("words", []):
            word_txt = w.get("word", "").strip()
            if w["end"] > clip_start and w["start"] < clip_end and word_txt:
                words.append(
                    {
                        "word": word_txt,
                        "start": (max(w["start"], clip_start) - clip_start) / speed,
                        "end": (min(w["end"], clip_end) - clip_start) / speed,
                    }
                )

    clip_dur_scaled = max(0.5, (clip_end - clip_start) / speed)
    header = (
        "[Script Info]\n"
        "Title: Dawah Shorts Captions\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Hormozi,Liberation Sans,64,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,1.5,0,1,4.5,2.0,2,60,60,360,1\n"
        "Style: Attribution,Liberation Sans,34,&H00E8E8E8,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0.5,0,1,3.0,1.5,8,60,60,150,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    events: list[str] = []
    if attribution_line:
        safe_attr = re.sub(r"[^\x20-\x7E]", "", attribution_line).replace("{", "").replace("}", "").strip()[:80]
        if safe_attr:
            events.append(
                f"Dialogue: 1,0:00:00.00,{fmt_ass_time(clip_dur_scaled)},Attribution,,0,0,0,,{safe_attr}"
            )

    i = 0
    while i < len(words):
        chunk = words[i : i + 2]
        st = fmt_ass_time(chunk[0]["start"])
        en = fmt_ass_time(max(chunk[-1]["end"], chunk[0]["start"] + 0.12))
        styled: list[str] = []
        for w in chunk:
            clean = re.sub(r"[^a-zA-Z]", "", w["word"].split("'")[0]).lower()
            txt = w["word"].upper().replace("{", "").replace("}", "")
            if clean in POWER_WORDS:
                styled.append(r"{\c&H0018C5F5&}" + txt + r"{\c&H00FFFFFF&}")
            else:
                styled.append(txt)
        events.append(f"Dialogue: 0,{st},{en},Hormozi,,0,0,0,," + " ".join(styled))
        i += 2

    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
