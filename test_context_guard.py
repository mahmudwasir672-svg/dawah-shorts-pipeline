import tempfile
import unittest
from pathlib import Path

from context_guard import (
    build_hormozi_ass,
    detect_sensitive_hits,
    is_clean_end,
    is_clean_start,
    select_context_safe_clips,
)


def make_seg(start: float, end: float, text: str) -> dict:
    words_raw = text.split()
    step = (end - start) / max(len(words_raw), 1)
    words = [
        {"word": w, "start": start + i * step, "end": start + (i + 1) * step}
        for i, w in enumerate(words_raw)
    ]
    return {"start": start, "end": end, "text": text, "words": words}


class ContextGuardTests(unittest.TestCase):
    def test_rejects_dangling_start_and_incomplete_end(self):
        segs = [
            make_seg(0.0, 5.0, "First premise without punctuation"),
            make_seg(5.1, 10.0, "And therefore he continued talking."),
            make_seg(12.0, 22.0, "The believer always guards his tongue before Allah."),
            make_seg(22.2, 32.0, "Sincerity in prayer brings peace to the heart and strengthens faith."),
            make_seg(32.3, 42.0, "Remember Allah in times of ease so He remembers you in hardship."),
            make_seg(42.4, 52.0, "Hold fast to the Quran and Sunnah every single day of your life."),
            make_seg(52.5, 58.0, "Wait, what if someone fails to do this?"),
            make_seg(58.2, 65.0, "He must repent immediately and return to Allah with a sincere heart."),
        ]

        self.assertFalse(is_clean_start(segs, 1))  # starts with "And"
        self.assertTrue(is_clean_start(segs, 2))   # pause > 0.45s + clean noun start
        self.assertFalse(is_clean_end(segs, 6))    # ends with '?'

        clips = select_context_safe_clips(segs, max_clips=2, min_sec=30.0, max_sec=60.0)
        self.assertEqual(len(clips), 1)
        self.assertGreaterEqual(clips[0]["start"], 12.0)
        self.assertTrue(clips[0]["text"].endswith("."))

    def test_rejects_cut_before_exception(self):
        segs = [
            make_seg(1.0, 12.0, "A Muslim should never break his fast before sunset."),
            make_seg(12.1, 16.0, "Except if there is a genuine life-threatening emergency."),
        ]
        self.assertFalse(is_clean_end(segs, 0))  # next sentence starts with "Except" without long pause

    def test_sensitive_topic_flagged(self):
        hits = detect_sensitive_hits("This is clear shirk and the ruling is haram.")
        self.assertEqual(hits, ["haram", "ruling", "shirk"])

    def test_ass_generation(self):
        segs = [
            make_seg(0.0, 4.0, "Remember Allah and keep your heart pure."),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            ass_path = Path(tmp) / "test.ass"
            build_hormozi_ass(segs, 0.0, 4.0, 1.15, ass_path, attribution_line="Shaykh Ahmad Musa Jibril")
            content = ass_path.read_text(encoding="utf-8")
            self.assertIn("Style: Hormozi", content)
            self.assertIn("Style: Attribution", content)
            self.assertIn(r"{\c&H0018C5F5&}ALLAH{\c&H00FFFFFF&}", content)


if __name__ == "__main__":
    unittest.main()
