#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pipeline.py - drive the ecom-video-slices asset pipeline from a plan JSON.

Usage:
    python pipeline.py probe   <source>
    python pipeline.py contacts <source> <workdir> [--step 2] [--starts 0,36,...]
    python pipeline.py frames  <source> <workdir> <frame_numbers_csv> [--cols 4]
    python pipeline.py render  <source> <plan.json> <outdir>
    python pipeline.py verify  <plan.json> <outdir>

See assets/plan.example.json for the plan schema. All output is clean:
no subtitles, no on-screen text overlays, no burned-in captions.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import videolib as V  # noqa: E402


def cmd_probe(args):
    s = V.summarize(V.probe(args.source))
    print(json.dumps(s, ensure_ascii=False, indent=2))


def cmd_contacts(args):
    Path(args.workdir).mkdir(parents=True, exist_ok=True)
    outs = []
    for start in args.starts:
        name = "contact_%03ds.jpg" % start
        out = str(Path(args.workdir) / name)
        V.contact_sheet(args.source, out, seconds_per_frame=args.step, start=start)
        outs.append(out)
        print("wrote", out)
    print("COVERAGE: each sheet spans cols*rows*step seconds from its start. "
          "If total duration exceeds that, add another start value.")


def cmd_frames(args):
    Path(args.workdir).mkdir(parents=True, exist_ok=True)
    nums = [int(x) for x in args.frame_numbers.split(",")]
    out = str(Path(args.workdir) / args.name)
    V.frame_strip(args.source, out, nums, cols=args.cols)
    print("wrote", out)


def cmd_render(args):
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    src = plan["source"]
    if Path(src).resolve() != Path(args.source).resolve():
        raise ValueError("CLI source does not match the source in the plan")
    V.check_render_source(src)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "review-keyframes").mkdir(exist_ok=True)
    report = {"outputs": [], "checks": []}

    for sl in plan.get("slices", []):
        out = str(outdir / sl["file"])
        V.encode_slice(src, out, sl["start"], sl["duration"])
        report["outputs"].append(sl["file"])
        report["checks"].append(V.verify_asset(out, expect_duration=sl["duration"]))
        print("rendered", sl["file"])

    if plan.get("full_clean"):
        fc = plan["full_clean"]
        out = str(outdir / fc["file"])
        if fc.get("duration"):
            V.encode_slice(src, out, 0, fc["duration"])
        else:
            V.encode_full(src, out)
        report["outputs"].append(fc["file"])
        report["checks"].append(V.verify_asset(out, expect_duration=fc.get("duration")))
        print("rendered", fc["file"])

    for job in plan.get("concat", []):
        out = str(outdir / job["file"])
        info = V.encode_concat(
            src, out,
            [(seg[0], seg[1]) for seg in job["segments"]],
            target_duration=job.get("target_duration"),
        )
        report["outputs"].append(job["file"])
        report["checks"].append(V.verify_asset(out, expect_duration=job.get("target_duration")))
        print("rendered", job["file"], "segments_sum=%.3f" % info["expected"])

    for gif in plan.get("gifs", []):
        out = str(outdir / gif["file"])
        info = V.encode_gif(
            src, out,
            [(w[0], w[1]) for w in gif["windows"]],
            fps=gif.get("fps", 12),
            width=gif.get("width", 432),
            target_duration=gif.get("target_duration", 6.0),
        )
        report["outputs"].append(gif["file"])
        report["checks"].append(V.verify_asset(out, expect_duration=gif.get("target_duration", 6.0)))
        report["gif_info"] = info
        print("rendered", gif["file"], "duration=%.3f" % info["actual_duration"])

    for kf in plan.get("keyframes", []):
        out = str(outdir / "review-keyframes" / kf["file"])
        V.extract_frame_at_time(src, out, kf["time"])
        report["outputs"].append("review-keyframes/" + kf["file"])
        print("rendered", kf["file"])

    for cover in plan.get("covers", []):
        out = str(outdir / cover["file"])
        if "frame" in cover:
            V.extract_frame_by_number(src, out, cover["frame"])
        else:
            V.extract_frame_at_time(src, out, cover["time"])
        report["outputs"].append(cover["file"])
        print("rendered", cover["file"], "-- EYEBALL this frame for faces/text")

    (outdir / "_render_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for c in report["checks"]:
        assert c["subtitle_streams"] == 0, "subtitle stream leaked into a deliverable"
    print("\nALL CLEAN: subtitle_streams == 0 on every video deliverable.")


def cmd_verify(args):
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    outdir = Path(args.outdir)
    expected = [(job["file"], job["duration"]) for job in plan.get("slices", [])]
    if full_clean := plan.get("full_clean"):
        duration = full_clean.get("duration") or V.summarize(V.probe(plan["source"]))["duration"]
        expected.append((full_clean["file"], duration))
    expected.extend((job["file"], job.get("target_duration")) for job in plan.get("concat", []))
    expected.extend((job["file"], job.get("target_duration", 6.0)) for job in plan.get("gifs", []))
    expected.extend((job["file"], None) for job in plan.get("covers", []))
    expected.extend(("review-keyframes/" + job["file"], None) for job in plan.get("keyframes", []))

    for name, duration in expected:
        summary = V.verify_asset(str(outdir / name), expect_duration=duration)
        print(f"OK  {name}  {summary['duration']:.2f}s  subs={summary['subtitle_streams']}")
    print("VERIFY PASSED")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("probe")
    a.add_argument("source")
    a.set_defaults(func=cmd_probe)

    a = sub.add_parser("contacts")
    a.add_argument("source")
    a.add_argument("workdir")
    a.add_argument("--step", type=float, default=2.0)
    a.add_argument("--starts", type=lambda s: [float(x) for x in s.split(",")], default=[0.0])
    a.set_defaults(func=cmd_contacts)

    a = sub.add_parser("frames")
    a.add_argument("source")
    a.add_argument("workdir")
    a.add_argument("frame_numbers", help="comma-separated exact frame indices")
    a.add_argument("--cols", type=int, default=4)
    a.add_argument("--name", default="frames.jpg")
    a.set_defaults(func=cmd_frames)

    a = sub.add_parser("render")
    a.add_argument("source")
    a.add_argument("plan")
    a.add_argument("outdir")
    a.set_defaults(func=cmd_render)

    a = sub.add_parser("verify")
    a.add_argument("plan")
    a.add_argument("outdir")
    a.set_defaults(func=cmd_verify)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
