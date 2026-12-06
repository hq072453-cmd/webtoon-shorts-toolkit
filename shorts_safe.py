#!/usr/bin/env python3
"""
webtoon-shorts-toolkit :: shorts_safe.py

Reframe a clip for YouTube Shorts / Instagram Reels / TikTok at 1080x1920
while keeping the artwork clear of the app UI (caption, buttons, action rail).

The clip is never cropped in the middle of the frame: it is scaled to fit a
safe box, and a blurred, darkened copy of the same frame fills the rest of the
canvas. Audio is copied through when the source has it.

Safe box (defaults, measured against the current Shorts/Reels UI)
    top    130 px
    bottom 360 px   (caption + progress bar)
    left    80 px
    right  196 px   (like / comment / share rail)

Usage
-----
  python shorts_safe.py clips/ -o out/
  python shorts_safe.py ep08.mp4 -o out/ --crf 18
  python shorts_safe.py ep08.mp4 -o out/ --safe-bottom 400 --dry-run

Options
-------
  -o, --out DIR        output folder
  --safe-top/-bottom/-left/-right N   safe box margins in pixels
  --bg-blur N          background blur (boxblur radius, default 30)
  --bg-brightness F    background brightness delta (default -0.32)
  --bg-saturation F    background saturation multiplier (default 0.55)
  --crf N              x264 quality, lower is better (default 18)
  --preset NAME        x264 preset (default veryfast)
  --dry-run            print the ffmpeg command instead of running it
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi")

CANVAS_W, CANVAS_H = 1080, 1920


def ffmpeg_binary():
    """Prefer a system ffmpeg, fall back to the imageio-ffmpeg wheel."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg not found. Install it, or: pip install imageio-ffmpeg")


def collect_clips(targets):
    clips = []
    for target in targets:
        if os.path.isdir(target):
            for name in sorted(os.listdir(target)):
                if name.lower().endswith(VIDEO_EXT):
                    clips.append(os.path.join(target, name))
        elif os.path.isfile(target):
            clips.append(target)
        else:
            raise SystemExit(f"input not found: {target}")
    if not clips:
        raise SystemExit("no video files found")
    return clips


def build_filter(args):
    """Filter graph: blurred fill background + safe-box foreground."""
    box_w = CANVAS_W - args.safe_left - args.safe_right
    box_h = CANVAS_H - args.safe_top - args.safe_bottom
    if box_w <= 0 or box_h <= 0:
        raise SystemExit("safe box margins leave no room for the clip")

    background = (
        f"scale={CANVAS_W}:{CANVAS_H}:force_original_aspect_ratio=increase,"
        f"crop={CANVAS_W}:{CANVAS_H},"
        f"boxblur={args.bg_blur}:5,"
        f"eq=brightness={args.bg_brightness}:saturation={args.bg_saturation}"
    )
    foreground = (
        f"scale={box_w}:{box_h}:force_original_aspect_ratio=decrease:flags=lanczos"
    )
    overlay = f"overlay={args.safe_left}+({box_w}-w)/2:{args.safe_top}+({box_h}-h)/2"

    return f"[0:v]{background}[bg];[0:v]{foreground}[fg];[bg][fg]{overlay}[out]"


def run(src, dst, args):
    cmd = [
        ffmpeg_binary(), "-y", "-hide_banner", "-loglevel", "error",
        "-i", src,
        "-filter_complex", build_filter(args),
        "-map", "[out]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        dst,
    ]
    if args.dry_run:
        print(" ".join(cmd))
        return True

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stderr[-3000:], file=sys.stderr)
        return False
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description="Reframe clips to 1080x1920 with a UI-safe area.")
    parser.add_argument("inputs", nargs="+", help="video files and/or folders")
    parser.add_argument("-o", "--out", required=True, help="output folder")
    parser.add_argument("--safe-top", type=int, default=130)
    parser.add_argument("--safe-bottom", type=int, default=360)
    parser.add_argument("--safe-left", type=int, default=80)
    parser.add_argument("--safe-right", type=int, default=196)
    parser.add_argument("--bg-blur", type=int, default=30)
    parser.add_argument("--bg-brightness", type=float, default=-0.32)
    parser.add_argument("--bg-saturation", type=float, default=0.55)
    parser.add_argument("--crf", type=int, default=18)
    parser.add_argument("--preset", default="veryfast")
    parser.add_argument("--suffix", default="_shorts", help="output filename suffix")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    clips = collect_clips(args.inputs)
    ok = 0

    for src in clips:
        stem = os.path.splitext(os.path.basename(src))[0]
        dst = os.path.join(args.out, f"{stem}{args.suffix}.mp4")
        print(f"{src} -> {dst}")
        if run(src, dst, args):
            ok += 1

    print(f"done: {ok}/{len(clips)} clip(s) written to {args.out}")
    return 0 if ok == len(clips) else 1


if __name__ == "__main__":
    sys.exit(main())
