# Bulletproof Dawah Shorts Pipeline (`@Global_Message` & `ahmadjibril.org`)

Zero-laptop-storage, near-zero-AI-credit pipeline to generate up to **100 Shorts/day** from YouTube (`https://www.youtube.com/@Global_Message/videos`) or Rumble into **1080×1920 vertical YouTube Shorts & Facebook Reels** with **anti-fitnah context protection**.

## Anti-Fitnah Context Guardrails
1. **No dangling starts**: Never begins a clip on continuation words (`and`, `but`, `so`, `except`, `because`, `they`, `he`, etc.) or mid-sentence.
2. **No cut-off rulings**: Never ends on questions (`?`), open prepositions/conjunctions, or right before an exception (`except`, `unless`, `however`).
3. **Full-context duration (`35–75s`)**: Gives enough room for premise + evidence + conclusion.
4. **Sensitive-topic quarantine (`outputs/needs_review/`)**: Clips mentioning sensitive rulings (`takfir`, `shirk`, `halal`, `haram`, `jihad`, `divorce`, `bidah`, `rulers`, etc.) go into `needs_review/` alongside a `.txt` transcript + source URL for quick human verification, while general reminders go to `outputs/ready/`.
5. **Optional text-only AI verification (`VERIFY_WITH_GEMINI`)**: Disabled by default (**0 AI credits**). When enabled with a free-tier Gemini API key, runs one tiny text-only context check per lecture before rendering.
6. **Top source attribution**: Burns the source lecture title at the top so viewers can always find the full lecture.

## Files
- [`dawah_shorts_colab.ipynb`](./dawah_shorts_colab.ipynb) — Google Colab notebook (T4 GPU, resumable `progress.json` + `shorts_manifest.csv` on Google Drive, deletes `/tmp` source video immediately after each lecture).
- [`context_guard.py`](./context_guard.py) & [`test_context_guard.py`](./test_context_guard.py) — Standalone tested Python module & unit tests for the anti-fitnah boundary rules.
- [`extract_catalog.py`](./extract_catalog.py), [`lectures_catalog.csv`](./lectures_catalog.csv), [`lectures_catalog.json`](./lectures_catalog.json) — Complete 415-video Rumble catalog from `ahmadjibril.org`.

## Quick Start
1. Open [Google Colab](https://colab.research.google.com/) and upload [`dawah_shorts_colab.ipynb`](./dawah_shorts_colab.ipynb) (replace the earlier version if already open).
2. Set **Runtime → Change runtime type → T4 GPU**.
3. Leave `SOURCE_URL = "https://www.youtube.com/@Global_Message/videos"` and `DAILY_SHORT_TARGET = 100` (or set `10` for a quick test).
4. Press **`Ctrl+F9`** (**Runtime → Run all**) and approve the Google Drive mount prompt.
5. Check `MyDrive/Dawah_Shorts/outputs/ready/` (and `needs_review/` + `shorts_manifest.csv`).
