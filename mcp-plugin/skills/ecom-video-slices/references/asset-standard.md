# Asset Standard

Encoding and naming specification for every deliverable. Reproduce exactly.

## Built-in encoding preset (compatible SDR MP4 only)

```
-c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p
-c:a aac -b:a 128k
-movflags +faststart
```

- Preserve source resolution (no scaling/cropping on slices).
- Preserve source fps (30fps in all validated runs).
- Never add `-c:s`, never map a subtitle stream, never use `drawtext`/`subtitles`/`ass` filters.
- All MP4s must report `subtitle_streams == 0` on ffprobe.

## Duration targets

| Asset | Target | Tolerance |
|-------|--------|-----------|
| Slices | per plan (source-derived) | exact |
| Full clean | full source minus hard URL | exact |
| Montage | 25.0s | ±0.15s |
| Outreach | 15.0s | ±0.15s |
| GIF | ~6s | ~5.9–6.0s acceptable |
| Keyframes | single frames | n/a |
| Covers | single frames, 9:16 | n/a |

## Naming convention

```
01_Slice1_<Product>_<Ns>.mp4
02_Slice2_<Product>_<Ns>.mp4
03_Slice3_<Unboxing|FullOutfit>_<Ns>.mp4
04_Full_Clean_<Ns>.mp4
05_Montage_<Theme>_25s.mp4
06_Outreach_15s_Clean.mp4
07_CustomPrint_6s.gif
08_Cover_9x16.jpg
09_Cover_Alt_Front_9x16.jpg
review-keyframes/review_<timestamp>_<detail>.jpg
```

Use ASCII in filenames; replace spaces with underscores. For non-ASCII product names, use a short latin slug.

## GIF spec

- 432x768, 12fps, two windows concatenated.
- `palettegen=stats_mode=diff` + `paletteuse=dither=sierra2_4a`.
- Each window time-stretched so it contributes exactly `12 * (6 / n_windows)` frames (36 frames for 2 windows); lock with `trim=end_frame=36`.
- `-loop 0`.
- GIF frame-delay granularity is 1/100s, so a 6.0s target typically reads ~5.93s. This is expected; do not pad artificially.

## Cover spec

- Extract by exact frame index (`select='eq(n,N)'`) using `pipeline.py frames` first to pick the frame.
- For creator-unboxing deliverables, output **four aspect ratios**: 9:16 (720x1280), 3:4 (900x1200), 4:3 (1200x900), 1:1 (1000x1000). See [creator-unboxing-playbook.md](creator-unboxing-playbook.md) for crop recipes.
- For the classic 9-piece set, cover remains 9:16 matching source (720x1280 or 576x1024).
- Main cover: product-only / back of jersey, **no face**, **no burned-in subtitle** — use dense 0.25s frame scans to find subtitle-free instants. Alternate: front view, labelled `_Alt_Front_`.
- 4:3 from a 9:16 source: do not hard-crop (cuts the back number). Scale the full product into a 4:3 canvas and extend the sides with the source jersey texture.

## PDP cover spec (2026-12-08, iron rule #3)

For product-detail-page image/video covers, **human face outranks product** — pick a clear creator-facing frame over a product-only frame. This differs from the face-free social-slice main cover above. For fixed-ratio containers (e.g. 1083×945), deliver two variants: `cover` (center-crop, no distortion, larger subject — **primary**) and `contain-white` (fit inside with side whitespace, full garment — alternate). See [creator-unboxing-playbook.md](creator-unboxing-playbook.md) §5.

## Platform versions (2026-12-08)

- Source **native 16:9**: YouTube 16:9 + TikTok 9:16 + Ins 1:1 allowed.
- Source **not 16:9** (9:16 / 1:1 / other): YouTube 16:9 version is **forbidden** (user-level MEMORY.md iron rule #2). No blur-fill, bars, stretch or crop-padding. Output only TikTok 9:16 + Ins 1:1.
- Creator-unboxing sources must keep talking-head segments at head and tail (≥3s each, tail includes product recommendation) with **audio retained**; see [creator-unboxing-playbook.md](creator-unboxing-playbook.md).

## Review keyframes

- Three stills at timestamps covering: back number / name, front detail, full product.
- Quality `-q:v 2`.
- Stored under `review-keyframes/`.

## Delivery checks

Run the independent verifier on the final output directory. Visually inspect the delivered files for in-frame subtitles, product coverage and face visibility on the main cover. Retain the plan and verification evidence in the task's designated work directory.
