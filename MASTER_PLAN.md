# Master Serial Plan: Automated Dawah Shorts Pipeline (`#001` – `#829`)

**Total Unique Lecture Inventory**: **829 lectures** (`414` unique Rumble lectures from `ahmadjibril.org` + `415` net eligible YouTube-exclusive lectures from `@Global_Message`), organized into **7 Waves** (~35–40 daily 100-Short batches).

---

## 1. Broader Master Plan (Automated Daily GitHub Actions Architecture)

### Core Guarantees
- **Zero Laptop Storage**: Everything runs inside ephemeral GitHub Actions `ubuntu-latest` `/tmp/dawah_work/<id>/` and deletes source media immediately after rendering each lecture.
- **Zero AI Credits (Default)**: Transcription runs locally on CPU via `faster-whisper` (`small.en`, `int8`, `vad_filter=True`), and `context_guard.py` enforces anti-fitnah cut rules deterministically (`VERIFY_WITH_GEMINI = False`).
- **Target Throughput (~100 Shorts/Day)**:
  - **4-shard GitHub Actions matrix** (`DAILY_SHORT_TARGET = 25` per shard = `100` Shorts/day) triggered on a daily cron (`schedule`), ~45–90 min/shard.
  - Shards claim non-overlapping items from `master_queue.json` (`idx % 4 == shard_id` among undone items) and merge `progress.json` + `shorts_manifest.csv` into a `state` branch via a final `merge-state` job.

### Pipeline Stages (Per Lecture)
1. **Fetch Next Item**: Pull next undone lecture from `master_queue.json` (skip `<180s` or already recorded in `progress.json`).
2. **Audio-First Download & Chunked Transcription**:
   - Download audio-only first (`bestaudio` -> 16 kHz mono WAV) using `yt-dlp[default,curl-cffi]` + **`deno`** (for YouTube) + `--impersonate chrome` (for Rumble).
   - Chunk audio >30 min into 25-min segments (15s overlap) so 1h–8.92h lectures never exceed RAM or the 6h GitHub Actions timeout.
3. **Anti-Fitnah Context Selection (`context_guard.py`)**:
   - **Boundary rules**: Never start on dangling connectors (`and`, `but`, `so`, `except`, `because`, `they`, `he`, ...); never end on `?`, open prepositions, or `<1.2s` before `except`/`unless`/`but`/`however`/`provided`.
   - **Window sizing**: `35–75s` (`>=45s` when sensitive fiqh/aqeedah terms appear). Dynamic `max_clips`: `4` (`<30m`), `6` (`30–60m`), `8–12` (`60m+`).
   - **Quarantine routing**: General reminders -> `outputs/ready/`; sensitive rulings (`takfir`, `shirk`, `halal/haram`, `jihad`, `divorce`, `bidah`, `rulers`, etc.) -> `outputs/needs_review/` with side-by-side `.txt` transcript + timestamps + source URL.
   - **Zero-clip audit**: Lectures yielding 0 safe clips are logged as `"status": "no_clean_clips"` rather than silently marked done.
4. **Windowed Video Fetch & 9:16 Render**:
   - Only when `len(clips) > 0`, fetch `<=720p` video (windowed `--download-sections` ±3s or `<=720p` MP4), generate Hormozi `.ass` captions + sanitized top attribution banner (`fonts-liberation` + `fonts-noto-core` so Arabic/ligatures never render as boxes), render `1080×1920` at `SPEED_FACTOR = 1.10`.
5. **Cleanup & Output Sync**: Delete `/tmp/dawah_work/<id>/`, upload `ready/` & `needs_review/` to GitHub Actions Artifacts (and optionally `rclone` to Google Drive), and checkpoint `progress.json` + `shorts_manifest.csv`.

### Pre-Run Catalog Fixes Required on `lectures_catalog.json`
1. Strip the concatenated second URL on `13-explanation-of-furu-al-fiqh` (`v5jlamt` ... `?playlist_id=SkvRBxSmVtQ`).
2. Attach `42-explanation-of-furu-al-fiqh` (`v7addba`) into `SkvRBxSmVtQ` at position `#42`.
3. Deduplicate `v5v0ohn` (*A Golden Opportunity This Ramadan*), keeping it once in `P0M_zXPXz3I` and removing the duplicate slug from `FxAbz74RxTc`.
4. Sort `LAR0ZvW3qks`, `P0M_zXPXz3I`, `VTjY3H7bBoA`, and `WgCzIaMXuLc` by curriculum/episode order rather than alphabetical slug order.

---

## 2. Serial Lecture-by-Lecture Plan (`#001` – `#829`)

### Part A: `ahmadjibril.org` Rumble Archive — Shaykh Ahmad Musa Jibril (`#001–#414`, 414 Unique Lectures)

#### Wave 1 — Core Aqeedah & Foundations (`#001–#041` | 41 lectures | ~164 Shorts | Days 1–2)
1. **`#001–#037` (37) — The Tawheed Series: Explanation of Al-Usul Ath-Thalatha** (`LAR0ZvW3qks`)
   - `#001–#008`: Intro & BismAllah Pt. I–VIII (`v5cw7q1`, `v5cw81e`, `v5disbx`, `v5dislo`, `v5ditm5`, `v5eb0wd`, `v5eaz9p`, `v5eb2gt`)
   - `#009`: Da'wah (`v5eb3e4`)
   - `#010–#011`: Patience Pt. I–II (`v5eb2hh`, `v5futu5`)
   - `#012–#013`: Surah Al-Asr Pt. I–II (`v5futwz`, `v5gu3cz`)
   - `#014–#017`: The Creator (`v5fuuzx`), All-Provider (`v5fuv3h`), Purpose & Submission (`v5ghd0j`), Obedience & Consequence (`v66d80s`)
   - `#018–#022` *(high `needs_review/`)*: Shirk Al-Uluhiyyah Pt. I–II (`v5ghdt9`, `v5ghehw`), Wala' & Bara' Pt. I–III (`v5gheb1`, `v5gtog5`, `v5gtpdt`)
   - `#023–#026`: Guidance & Al-Hanifiyyah (`v5gtpj6`), Worshipping Allah Alone (`v5gtqot`), Sincerity (`v5gtr51`), Worship (`v5gtr5x`)
   - `#027–#030`: The Greatest Matter: Tawheed Pt. I–IV (`v5gttgl`, `v5gts21`, `v5gttfx`, `v5gttw1`)
   - `#031–#037`: Dua (`v5gtxgl`), Fear (`v5gtxrl`), Hope & Reliance (`v5gtxmt`), Raghbah & Khushu' (`v5gty11`), 'Inabah (`v5gtxx1`), Isti'anah (`v5gty2k`), Istighatha & Isti'adhah (`v5gty77`)
2. **`#038–#041` (4) — Explanation of Kitab At-Tawheed from Sahih Al-Bukhari** (`KHqiy1X6GwA`)
   - `#038–#041`: Intro Pt. I–III (`v6sllrt`, `v6t7h9b`, `v6ts5t9`), Chapter 01 Pt. I (`v6xyrnc`)

#### Wave 2 — Qur'an Tafsir, Istighfar & Heart Purification (`#042–#106` | 65 lectures | ~256 Shorts | Days 2–5)
3. **`#042–#056` (15) — Tafsīr Al-Qur'ān Al-'Adhīm: Al-Fātihah** (`fxjwu8twWBo`): Classes 01–15 (`v5hyvj9` .. `v66vbf7`)
4. **`#057–#064` (8) — Explanation of The Causes of Istighfār** (`XLfW43AFy9k`): Classes 01–08 (`v5hlfwd` .. `v5hljfx`)
5. **`#065–#092` (28) — Spiritual Purification Retreat (Ramadan 1446 AH)** (`WgCzIaMXuLc`)
   - `#065`: Trailer (`v6ohjgr` — auto-skipped if `<180s`)
   - `#066–#080`: Classes 01–15 (`v6oivwx` .. `v6om2el`)
   - `#081–#092`: Love of Allah + 11 Steps (`v6om2ic` .. `v6om3lx`)
6. **`#093–#106` (14) — Islamic Etiquette (`fxiEaTZCA2M`, 6) & Bulugh Al-Maram Manners (`egV28HftLMs`, 8)**
   - `#093–#098`: `v67eff4`, `v67eeov`, `v67eeyg`, `v67efkj`, `v67ef4a`, `v67efu4`
   - `#099–#106`: `v67e4md`, `v67e4tg`, `v67e5ep`, `v67egg7`, `v67e5qd`, `v67ege4`, `v67e5aj`, `v67e5mm`

#### Wave 3 — Ghuraba, Seerah, Sahabah & Legacy Series (`#107–#151` | 45 lectures | ~180 Shorts | Days 5–7)
7. **`#107–#125` (19) — The Ghuraba Series** (`HDKWhkYqytA`): Strangers (`v5gybut`), Islam Began Strange Pt. I–II (`v5gydne`, `v5gydd1`), Hostility Pt. I–II (`v5gy8hx`, `v5gy7hx`), Pledge of Tawheed Pt. I–III (`v5gy8s2`, `v5gy8v9`, `v5gy8zx`), Help of Allah (`v5gy8zh`), Al-Yaseen Pt. I–III (`v5gybgt`, `v5gybnt`, `v66viq4`), Boy and the King Pt. I–VII (`v77sjby` .. `v77si9q`)
8. **`#126–#134` (9) — Snippets from the Seerah** (`f_1-cvL3VTg`): `v67eacm` .. `v67e92d`
9. **`#135–#138` (4) — Lessons from the Battle of Badr** (`MIOdvs1bxpw`): `v67ec6v`, `v67ebgm`, `v67ebrg`, `v67ebzs`
10. **`#139–#142` (4) — The Sahabah** (`KmmZVuHyED8`): `v67earm`, `v67e9ka`, `v67eb2v`, `v67eak4`
11. **`#143–#146` (4) — Women with Legacies** (`azOAonfWysQ`): `v67rakv`, `v67raug`, `v67rb37`, `v67rbcd`
12. **`#147–#151` (5) — Mini-Series (`ZHjyVBpv3mk`, 3 + `USks-oT8l-w`, 2)**: Passion of 'Isa Pt. I–III (`v67rhzj` .. `v67ri0s`), Need of Prayer Pt. I–II (`v67rghs`, `v67rgms`)

#### Wave 4 — Structured Fiqh & Q&A Series (`#152–#272` | 121 lectures | ~484 Shorts | Days 7–12)
13. **`#152–#197` (46) — Explanation of Furu Al-Fiqh** (`SkvRBxSmVtQ` [45] + `v7addba` #42): Classes 01–46 sequentially
14. **`#198–#213` (16) — Comprehensive Fiqh of Fasting** (`AXQ_8IFzKCQ`): Classes 01–16 (`v5humyq` .. `v5huvn8`)
15. **`#214–#217` (4) — Ruling on Dua' for Deceased Non-Muslim** (`FPoC_HViPqI`): Classes 01–04 (`v5jg9ik` .. `v5jgait`) *(forced `needs_review/`)*
16. **`#218–#247` (30) — Ramadan 1445 AH Q&A Series** (`P0M_zXPXz3I`): `v5v0ohn` + 29 Q&A topics
17. **`#248–#272` (25) — General Q&A Series** (`BqoM4MxUaWU`): `v5i3cff` .. `v5i3jx1` *(high `needs_review/`)*

#### Wave 5 — Ramadan Series & Ummah Lectures (`#273–#351` | 79 lectures | ~316 Shorts | Days 12–15)
18. **`#273–#302` (30) — Gems of Ramadan** (`cwxtAILKVvg`): `v5h7ved` .. `v5jgzhw`
19. **`#303–#330` (28) — The Ultimate Victory / Ramadan Series** (`VTjY3H7bBoA`): Episodes 01–28 (`v5hljhd` .. `v5huh9h`)
20. **`#331–#344` (14) — Reminders & Aqeedah Collection** (`FHNfE-m3zFA`): `v67dlnv` .. `v67dna7`
21. **`#345–#351` (7) — Ummah, Captives & University of Yusuf** (`fN50Rq7JzQc`): `v5jgax5`, `v5jgb1x`, `v5jh7ic`, `v5jgczo`, `v5jgcbt`, `v5jh1yx`, `v66vg2a`

#### Wave 6 — Remaining `ahmadjibril.org` Standalone & Refutations (`#352–#414` | 63 lectures | ~252 Shorts | Days 15–18)
22. **`#352–#413` (62) — Standalone Lectures & Refutations** (`FxAbz74RxTc`, minus duplicate `v5v0ohn`)
23. **`#414` (1) — Standalone Aqeedah (`NO_PLAYLIST`)**: *Did Imam Muhammad Ibn ʿAbd al-Wahhāb Excuse Major Shirk with Ignorance?* (`v78dj08`)

---

### Part B: `@Global_Message` YouTube-Exclusive Archive (`#415–#829`, 415 Net Unique Eligible Lectures)

Deduped cleanly across `/videos` + all 14 playlists (excluding `26` unavailable, `3` external channels, `2` promos, `23` `<180s`, and `12` exact Rumble duplicates):

#### Wave 7A — Unique `@Global_Message` Series & Talks (`#415–#546` | 132 lectures | ~550+ Shorts | Days 18–24)
24. **`#415–#424` (10, 8.82h) — Legends Of Islam** (`PLGwMWxF_hQ688i4waGvVoV8Xi8-wtX-N7`)
25. **`#425–#443` (19, 6.46h) — Dawah** (`PLGwMWxF_hQ68qYgLDqL0umx4xA-QRf5Cf`)
26. **`#444–#447` (4, 0.91h) — The Major Signs** (`PLGwMWxF_hQ6_oLWCMmp_WKf_5Ur-tMWzb`)
27. **`#448–#449` (2, 1.18h) — Hijrah** (`PLGwMWxF_hQ6-RwCVot4x0-pfbGA5AhtP2`)
28. **`#450–#454` (5, 1.93h) — Ramadan (YT)** (`PLGwMWxF_hQ6_Z-haqEuXWaqwd1V2YvEy6`)
29. **`#455–#477` (23, 17.80h) — Walā’ and Barā** (`PLGwMWxF_hQ695ScP6vNij0waJFZq_aYac`, incl. 8.92h `EkSKF7y8RHA`)
30. **`#478–#485` (8, ~1.54h) — Unplaylisted `@Global_Message/videos`** (`6L6JAJMx-yM`, `QFXoWwmc2RY`, `TYx0j9oU2hU`, `U8n-jIAY0FI`, `awdjDFreaH4`, `7IjY6elIASs`, `YxEF3QQqdK0`, `JmBi0JmsBac`)
31. **`#486–#546` (61, 24.75h) — Ummah** (`PLGwMWxF_hQ6_4MWVlpBTDfIGTWSsRS5Mi`, incl. unlisted `10zS2M37XdI`, `MR3VNVAPFDY`)

#### Wave 7B — Topical Excerpts of Series Already Covered in Waves 1–4 (`#547–#818` | 272 lectures)
32. **`#547–#570` (24, 4.41h) — Kitāb At-Tawhīd (YT)** (`PLGwMWxF_hQ6-njsjb-FZERcd2tyaHxQ7K`)
33. **`#571–#578` (8, 0.88h) — Furu Al-Fiqh (YT)** (`PLGwMWxF_hQ68_x32acwBkidgWSMNYY5L4`)
34. **`#579–#580` (2, 0.73h) — Allah (YT)** (`PLGwMWxF_hQ68vxXHocO9AOjc16O37ck39`: `EIS1TOODBdk`, `ZVnJm6CkX0Q`)
35. **`#581–#585` (5, 0.35h) — Usool Ath-Thalatha (Small)** (`PLGwMWxF_hQ69XWh--miNdan9Jj98f8NGL`)
36. **`#586–#742` (157, 34.75h) — Usool At-Thalatha (Large)** (`PLGwMWxF_hQ692YBBcDKn9YGXbh7Uoqhzr`)
37. **`#743–#818` (76, 34.23h) — Ghuraba (Strangers) Series (YT)** (`PLGwMWxF_hQ6_dtPGV2oFREr_Q-f1x4Uce`)

#### Wave 7C — Remaining `Shaykh Abu Hamza Al-Masri` Playlist (`#819–#829` | 11 lectures, 4.21h)
38. **`#819–#829` (11)** — `PLGwMWxF_hQ6-0Ts-u-8-KBzeBe3Rm4ZXY` remaining unique items (note: `f_-8008WKU0` is Shaykh Ahmad Musa Jibril and should be promoted into Wave 7A if filtering out non-Jibril speakers).

---

## 3. Future Plan (Post-Launch Upgrades)
1. **Phase A — Speed & Context Hardening**: Windowed Gemini context (`±90s`), sentence-merging `.json3` YouTube auto-caption fast-path (~60–70% faster CPU transcription), MinHash transcript dedup between Waves 1–4 and Wave 7B, and `no_clean_clips` retry tracking.
2. **Phase B — Visual & Linguistic Polish**: Arabic/ligature rendering via `Noto Sans Arabic`/`Amiri`, possessive normalization in `POWER_WORDS` (`Allah's`), and 3-second hook headline overlays.
3. **Phase C — Automated Distribution & Weekly Sync**: `rclone` sync to Google Drive + static `review_index.html` for mobile approval of `needs_review/`, scheduled auto-posting from `ready/` only, and weekly cron catalog sync for new uploads.
