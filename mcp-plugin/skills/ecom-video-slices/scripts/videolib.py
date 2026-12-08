#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""videolib.py - shared ffmpeg helpers for ecom-video-slices.

Encodes the command templates validated across three real production runs
(Cubarsi/Kobe, 94/95 Maradona, Real Madrid/PSG). Every emitted video is
H.264/yuv420p + AAC with zero subtitle streams. NO subtitles and NO on-screen
text are ever generated; this is a hard, non-negotiable constraint.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

# ---------------------------------------------------------------------------
# Binary discovery
# ---------------------------------------------------------------------------

FFMPEG_CANDIDATES = [
    os.path.expanduser("~/.workbuddy-ai/binaries/ffmpeg-bin/ffmpeg.exe"),
    os.path.expanduser("~/.workbuddy-ai/binaries/ffmpeg-bin/ffmpeg"),
    "ffmpeg",
]
FFPROBE_CANDIDATES = [
    os.path.expanduser("~/.workbuddy-ai/binaries/remotion-bin/ffprobe.exe"),
    os.path.expanduser("~/.workbuddy-ai/binaries/ffmpeg-bin/ffprobe.exe"),
    os.path.expanduser("~/.workbuddy-ai/binaries/ffmpeg-bin/ffprobe"),
    "ffprobe",
]


def _first_existing(candidates):
    for candidate in candidates:
        if os.path.sep in candidate or "/" in candidate:
            if Path(candidate).is_file():
                return str(Path(candidate))
        elif shutil.which(candidate):
            return shutil.which(candidate)
    raise FileNotFoundError("No ffmpeg/ffprobe binary found in: " + ", ".join(candidates))


def find_ffmpeg() -> str:
    return _first_existing(FFMPEG_CANDIDATES)


def find_ffprobe() -> str:
    return _first_existing(FFPROBE_CANDIDATES)


def run(cmd: list[str], *, capture: bool = False) -> subprocess.CompletedProcess:
    """Run a command with UTF-8 safe output. Raises on non-zero exit."""
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "Command failed (%d): %s\n%s"
            % (proc.returncode, " ".join(cmd), proc.stderr[-2000:])
        )
    return proc


# ---------------------------------------------------------------------------
# Probe
# ---------------------------------------------------------------------------


def probe(source: str) -> dict:
    """Return stream/format metadata as a dict."""
    out = run(
        [find_ffprobe(), "-v", "error", "-show_format", "-show_streams", "-of", "json", source],
        capture=True,
    ).stdout
    return json.loads(out)


def summarize(info: dict) -> dict:
    """Extract the fields needed for planning from a probe() result."""
    video = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    audios = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    subs = [s for s in info.get("streams", []) if s.get("codec_type") == "subtitle"]
    fmt = info.get("format", {})
    return {
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": video.get("avg_frame_rate", video.get("r_frame_rate", "0/0")),
        "duration": float(video.get("duration") or fmt.get("duration") or 0),
        "nb_frames": int(video.get("nb_frames") or 0),
        "codec": video.get("codec_name"),
        "pix_fmt": video.get("pix_fmt"),
        "has_audio": bool(audios),
        "subtitle_streams": len(subs),
        "color": {
            "range": video.get("color_range"),
            "space": video.get("color_space"),
            "transfer": video.get("color_transfer"),
            "primaries": video.get("color_primaries"),
        },
    }


def check_render_source(source: str) -> None:
    streams = probe(source).get("streams", [])
    video = next((stream for stream in streams if stream.get("codec_type") == "video"), {})
    if (
        video.get("pix_fmt") not in {"yuv420p", "yuvj420p"}
        or video.get("color_transfer") in {"smpte2084", "arib-std-b67"}
        or video.get("color_primaries") == "bt2020"
        or any(
            any(marker in entry.get("side_data_type", "").lower()
                for marker in ("dovi", "dolby vision", "hdr", "mastering display", "content light"))
            for entry in video.get("side_data_list", [])
        )
    ):
        raise ValueError("HOLD: the built-in 8-bit SDR preset cannot preserve this source")


# ---------------------------------------------------------------------------
# Encoding presets
# ---------------------------------------------------------------------------

VIDEO_ENCODE = [
    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "128k",
    "-sn", "-movflags", "+faststart",
]


# ---------------------------------------------------------------------------
# Contact sheet (timeline recon)
# ---------------------------------------------------------------------------


def contact_sheet(
    source: str,
    out: str,
    *,
    seconds_per_frame: float = 2,
    start: float = 0,
    cols: int = 6,
    rows: int = 6,
    thumb_w: int = 200,
) -> None:
    """Build a tiled contact sheet for visual timeline mapping.

    IMPORTANT: a tile=MxN at fps=1/k only covers the first M*N*k seconds.
    For longer sources, call this twice with different `start` values to get
    the second half. This exact mistake caused a missed scene in one run.
    """
    thumb_h = round(thumb_w * 16 / 9) if _is_wide(source) else round(thumb_w * 16 / 9)
    # Source is vertical (9:16): height = width * 16/9
    vf = (
        "fps=1/%g,scale=%d:%d,tile=%dx%d:padding=4:margin=4"
        % (seconds_per_frame, thumb_w, thumb_h, cols, rows)
    )
    cmd = [find_ffmpeg(), "-hide_banner", "-loglevel", "error"]
    if start > 0:
        cmd += ["-ss", "%g" % start]
    cmd += ["-i", source, "-vf", vf, "-frames:v", "1", "-y", out]
    run(cmd)


def frame_strip(
    source: str,
    out: str,
    frame_numbers: list[int],
    *,
    cols: int = 4,
    thumb_w: int = 270,
) -> None:
    """Stack specific frame numbers side by side for detail inspection.

    Uses select='eq(n,N)+...' then tile. Frame numbers are exact (30fps sources
    were used in all three runs). Use this to verify back-number windows and
    cover candidates instead of guessing from a coarse contact sheet.
    """
    expr = "+".join("eq(n,%d)" % n for n in frame_numbers)
    h = round(thumb_w * 16 / 9)
    rows = (len(frame_numbers) + cols - 1) // cols
    vf = "select='%s',scale=%d:%d,tile=%dx%d:padding=3:margin=3" % (
        expr, thumb_w, h, cols, rows
    )
    run([find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", source,
         "-vf", vf, "-vsync", "0", "-frames:v", "1", "-y", out])


def _is_wide(source: str) -> bool:
    try:
        s = summarize(probe(source))
        return bool(s["width"] and s["height"] and s["width"] > s["height"])
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Asset primitives
# ---------------------------------------------------------------------------


def encode_slice(source: str, out: str, start: float, duration: float) -> None:
    """Straight time slice. -ss before -i for fast seek."""
    run([find_ffmpeg(), "-hide_banner", "-loglevel", "error",
         "-ss", "%g" % start, "-i", source, "-t", "%g" % duration,
         *VIDEO_ENCODE, "-y", out])


def encode_full(source: str, out: str) -> None:
    """Re-encode the whole source to the clean delivery preset."""
    run([find_ffmpeg(), "-hide_banner", "-loglevel", "error",
         "-i", source, *VIDEO_ENCODE, "-y", out])


def _concat_filter(
    segments: list[tuple[float, float]], *, has_audio: bool
) -> tuple[str, float]:
    """Build the trim graph and return its planned duration."""
    filters = []
    inputs = []
    for index, (start, end) in enumerate(segments):
        filters.append(f"[0:v]trim=start={start}:end={end},setpts=PTS-STARTPTS[v{index}]")
        inputs.append(f"[v{index}]")
        if has_audio:
            filters.append(f"[0:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{index}]")
            inputs.append(f"[a{index}]")
    output = "[v][a]" if has_audio else "[v]"
    filters.append(f"{''.join(inputs)}concat=n={len(segments)}:v=1:a={int(has_audio)}{output}")
    return ";".join(filters), sum(end - start for start, end in segments)


def encode_concat(source: str, out: str, segments: list[tuple[float, float]],
                  target_duration: float | None = None, tolerance: float = 0.15) -> dict:
    """Render a montage/outreach cut from (start,end) segment pairs.

    CRITICAL: segment durations MUST be summed and checked. Two earlier runs
    shipped a 19.1s '25s montage' and a 13.6s '15s cut' because the author
    forgot to add the segments up. This function asserts the sum matches the
    declared target before encoding, then re-probes the actual output.
    """
    if any(e <= s for s, e in segments):
        raise ValueError("Every segment must have end > start: %r" % (segments,))
    has_audio = summarize(probe(source))["has_audio"]
    graph, expected = _concat_filter(segments, has_audio=has_audio)
    audio_map = ["-map", "[a]"] if has_audio else []
    if target_duration is not None and abs(expected - target_duration) > tolerance:
        raise ValueError(
            "Segment sum %.3fs != target %.3fs (tolerance %.3f). "
            "Fix the plan before rendering: %r"
            % (expected, target_duration, tolerance, segments)
        )
    run([find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", source,
         "-filter_complex", graph, "-map", "[v]", *audio_map,
         *VIDEO_ENCODE, "-y", out])
    actual = summarize(probe(out))["duration"]
    if target_duration is not None and abs(actual - target_duration) > tolerance:
        raise RuntimeError(
            "Output duration %.3fs != target %.3fs despite plan check. "
            "Inspect concat graph: %s" % (actual, target_duration, graph)
        )
    return {"expected": expected, "actual": actual, "segments": segments}


def encode_gif(
    source: str,
    out: str,
    windows: list[tuple[float, float]],
    *,
    fps: int = 12,
    width: int = 432,
    target_duration: float = 6.0,
) -> dict:
    """Build a silent animated GIF from clean windows.

    Each window is time-stretched so it contributes exactly (fps *
    target_duration/len(windows)) frames. This matters because clean back-number
    windows in real footage are often ~1.9s; naively running fps=12 yields only
    ~3.8s total. Stretching preserves the clean frames while meeting the 6s
    deliverable duration.

    GIF frame-delay granularity is 1/100s, so actual duration may read ~5.93s
    for a 6.00s target. A 0.15s tolerance is normal and acceptable.
    """
    if not windows:
        raise ValueError("At least one GIF window is required")
    per_segment_frames = int(round(fps * target_duration / len(windows)))
    parts = []
    for i, (s, e) in enumerate(windows):
        span = e - s
        if span <= 0:
            raise ValueError("GIF window must have end > start")
        stretch = per_segment_frames / (span * fps)
        parts.append(
            "[0:v]trim=start=%g:end=%g,setpts=(PTS-STARTPTS)*%g,fps=%d,"
            "trim=end_frame=%d,setpts=PTS-STARTPTS,scale=%d:-1:flags=lanczos[v%d];"
            % (s, e, stretch, fps, per_segment_frames, width, i)
        )
    chain = "".join("[v%d]" % i for i in range(len(windows)))
    graph = (
        "".join(parts)
        + "%sconcat=n=%d:v=1:a=0,split[p1][p2];"
        "[p1]palettegen=stats_mode=diff[pal];"
        "[p2][pal]paletteuse=dither=sierra2_4a[out]" % (chain, len(windows))
    )
    run([find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", source,
         "-filter_complex", graph, "-map", "[out]", "-loop", "0", "-y", out])
    info = summarize(probe(out))
    return {"actual_duration": info["duration"], "width": info["width"],
            "height": info["height"], "per_segment_frames": per_segment_frames}


def extract_frame_at_time(source: str, out: str, seconds: float) -> None:
    """Fast keyframe extraction by timestamp (review stills)."""
    run([find_ffmpeg(), "-hide_banner", "-loglevel", "error",
         "-ss", "%g" % seconds, "-i", source, "-frames:v", "1",
         "-q:v", "2", "-y", out])


def extract_frame_by_number(source: str, out: str, frame: int) -> None:
    """Exact frame extraction by index (covers). ALWAYS eyeball the result to
    confirm no face is present; a frame with a profile face is not acceptable
    as the main cover under the user's no-face preference.
    """
    run([find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", source,
         "-vf", "select='eq(n,%d)'" % frame, "-vsync", "0",
         "-frames:v", "1", "-q:v", "2", "-y", out])


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------


def verify_clean(path: str) -> dict:
    """Assert a deliverable has a video stream and zero subtitle streams."""
    info = probe(path)
    s = summarize(info)
    if not s["width"] or not s["height"]:
        raise AssertionError("No video stream in %s" % path)
    if s["subtitle_streams"] != 0:
        raise AssertionError("Subtitle streams present in %s" % path)
    return s


def verify_asset(path: str, *, expect_duration: float | None = None,
                 tolerance: float = 0.15) -> dict:
    s = verify_clean(path)
    if expect_duration is not None and abs(s["duration"] - expect_duration) > tolerance:
        raise AssertionError(
            "Duration %.3fs != %.3fs for %s" % (s["duration"], expect_duration, path)
        )
    return s
