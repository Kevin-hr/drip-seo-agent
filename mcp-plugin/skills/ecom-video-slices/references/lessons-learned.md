# Lessons Learned

Concrete failures from the three validated runs and the guards that now prevent them.

## 1. Segment sums were wrong twice

- A "25s montage" rendered at **19.1s**; a "15s outreach cut" rendered at **13.6s**. Cause: the segment list was written from memory instead of summed.
- Guard now in `videolib.encode_concat()`: it sums all `(end-start)` values, compares to `target_duration` before encoding, and raises `ValueError` on mismatch. It then re-probes the rendered file and raises again if the actual duration differs.
- Verified: the guard rejects the exact 19.1s plan with `Segment sum 19.100s != target 25.000s`.

## 2. Contact sheet covered only the first half

- A 1fps 6x6 contact sheet of a 66.7s source only showed 0–36s. The second product (PSG) was initially misidentified because of this.
- Rule: pass enough `--starts` values to cover the full duration; each sheet spans `cols*rows*step` seconds. For a 66.7s source with step=2, 6x6=36 frames covers 72s — fine; with step=1 it covers only 36s and needs a second start of 36.

## 3. Back-number windows are short and must be verified per frame

- In the Real Madrid/PSG source, the clean "ARDA GÜLER 15" back window was ~26.0–27.9s and the clean PSG "7" window ~49.7–51.6s. A naive 26–29s / 48–51s pick put a face/turn into the GIF.
- Rule: use `pipeline.py frames` to inspect several exact frame indices around the candidate window before locking it.

## 4. GIF came out at 3.83s instead of 6s

- Cause: clean windows were only ~1.9s each; `fps=12` on them yielded ~23 frames per window, so total playback was ~3.8s.
- Fix in `videolib.encode_gif()`: time-stretch each window with `setpts=(PTS-STARTPTS)*k` where `k = per_segment_frames / (span*fps)`, then lock frames with `trim=end_frame=36`. Two windows × 36 frames at 12fps gives the 6s target.
- Residual: ffprobe reads ~5.93s because GIF delays round to 1/100s. Acceptable; do not chase 6.00s.

## 5. Cover had a face

- The first cover extracted at 49.5s showed the creator's profile plus a partial number. Re-extracting at exact frame 1510 (50.3s) gave a clean back view with the full `7`.
- Rule: never trust a single timestamp guess; run a frame strip, pick a face-free frame, extract, then open the produced image once to confirm.

## 6. Mirror selfie text looked "wrong"

- Sponsor word on the PSG jersey appeared reversed because the creator filmed in a mirror. Not a subtitle, not an error to correct. Do not flip the source; mention it as a source characteristic.

## 7. Burned-in subtitles: verdict depends on source type (revised 2026-12-08)

The verifier checks streams only. Burned-in captions are pixels in the picture, so `subtitle_streams == 0` and verify PASSES — an earlier batch delivered 7 such sources believing them compliant. On 2026-11-21 the user ordered all 7 discarded; on **2026-12-08 the user formally amended iron rule #1** to add a creator-unboxing exception.

- **Own-creator unboxing / try-on / intro footage** (shot by the user's own creator for the store product area): burned-in narration subtitles **native to the source are allowed to remain** — process the source normally, do not reject it. `subtitle_streams==0` is not a rejection condition for these.
- **Any other source** (third-party, purchased, or unknown provenance): still **reject the whole source** — no 9-piece set, no HOLD-as-clean, no crop/delogo (leaves blur and does not fully remove glyphs).
- Unconditionally banned for all sources: newly burned subtitles (`drawtext`/`subtitles`/`ass`), added subtitle streams, generated `.srt/.vtt/.ass`, transcription/translation/captions, subtitles as an "optional extra".
- `HOLD` remains correct for unrelated limitations (unverifiable HDR/color, missing second product).
- When provenance is ambiguous, ask once; do not assume the exception applies.

## Reference run facts

| Run | Source | Duration | Key windows |
|-----|--------|----------|-------------|
| Cubarsi/Kobe + Dortmund | 576x1024 | 86.47s | unbox 0–20; Barça 22–44 (back 35–38); BVB 56–72 (back 66–68); hard URL from 80.5s |
| Maradona retro | 720x1280 | 21.7s | front 0–1.4; back 1.5–2.7 (cover n=90); front detail 4.5–13; full look 13–21.7 |
| Real Madrid / PSG | 720x1280 | 66.73s | unbox 0–25; RM 25–38 (back 26.0–27.9); PSG 41–66.7 (back 49.7–51.6, cover n=1510) |
