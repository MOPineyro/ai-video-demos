#!/usr/bin/env python3
"""Build a labelled side-by-side or grid comparison MP4 with ffmpeg.

Each panel gets a caption band above it (a title line and an optional
subtitle line). The band is drawn with PIL because this ffmpeg build has
no drawtext filter, then overlaid with ffmpeg.

Example (two panels side by side, 24 fps, audio from the second clip):

  python3 -I tools/compare.py --out output/comparison.mp4 \
      --size 960x540 --cols 2 --fps 24 --audio-from 1 \
      --panel input/a.mp4 "Original" "1080p, 23.976 fps" \
      --panel output/b.mp4 "Relit" "minimax/h3-max/relight"

Timing modes:
  index  Frame N of every panel is shown together (setpts=N/FPS/TB).
         Use when a model returned the same frames with a different
         frame-rate tag (for example 24 fps instead of 23.976).
  pts    Each panel is resampled to FPS by its own timestamps (fps=FPS).
         Use when the clips really have different frame rates.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction

from PIL import Image, ImageDraw, ImageFont

FONT_DIR = "/System/Library/Fonts/Supplemental"
BOLD_FONTS = [f"{FONT_DIR}/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"]
REGULAR_FONTS = [f"{FONT_DIR}/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]

BAND_BG = (18, 18, 18)
BAND_BG_HIGHLIGHT = (156, 52, 12)
TITLE_RGB = (255, 255, 255)
SUB_RGB = (200, 200, 200)


def load_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def fitted_font(draw, text, candidates, size, max_w):
    while size > 10:
        font = load_font(candidates, size)
        if draw.textlength(text, font=font) <= max_w:
            return font
        size -= 1
    return load_font(candidates, size)


def make_label(path, w, h, title, sub, highlight, tag):
    img = Image.new("RGB", (w, h), BAND_BG_HIGHLIGHT if highlight else BAND_BG)
    draw = ImageDraw.Draw(img)
    pad = max(8, h // 6)
    tag_w = 0
    if tag:
        tag_font = load_font(BOLD_FONTS, int(h * 0.30))
        tag_w = int(draw.textlength(tag, font=tag_font)) + pad
        draw.text((w - pad - tag_w + pad, h // 2), tag, font=tag_font,
                  fill=TITLE_RGB, anchor="lm")
    max_w = w - 2 * pad - tag_w
    if sub:
        title_font = fitted_font(draw, title, BOLD_FONTS, int(h * 0.38), max_w)
        sub_font = fitted_font(draw, sub, REGULAR_FONTS, int(h * 0.27), max_w)
        draw.text((pad, int(h * 0.30)), title, font=title_font, fill=TITLE_RGB, anchor="lm")
        draw.text((pad, int(h * 0.72)), sub, font=sub_font, fill=SUB_RGB, anchor="lm")
    else:
        title_font = fitted_font(draw, title, BOLD_FONTS, int(h * 0.45), max_w)
        draw.text((pad, h // 2), title, font=title_font, fill=TITLE_RGB, anchor="lm")
    img.save(path)


MONEY_RE = re.compile(r"\s*\$\s?\d[\d.,]*")


def no_money(text):
    """Captions never show prices: drop any $ amount and tidy the spacing."""
    out = MONEY_RE.sub("", text or "")
    return re.sub(r" {4,}", "   ", out).strip(" ,")


def parse_size(s):
    w, h = s.lower().split("x")
    return int(w), int(h)


def even(n):
    return n + (n % 2)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--panel", nargs="+", action="append", required=True,
                    metavar=("PATH", "TITLE"),
                    help='PATH "Title" ["Subtitle"]; repeat once per panel')
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", default="960x540", help="panel video size WxH")
    ap.add_argument("--cols", type=int, default=0, help="panels per row (default: all in one row)")
    ap.add_argument("--fps", default="24", help="output frame rate, e.g. 24 or 24000/1001")
    ap.add_argument("--frames", type=int, default=0, help="stop after N output frames")
    ap.add_argument("--timing", choices=["index", "pts"], default="index")
    ap.add_argument("--fit", choices=["stretch", "pad"], default="stretch")
    ap.add_argument("--norm", default="", help="scale every panel to WxH before --crop")
    ap.add_argument("--crop", default="", help="crop W:H:X:Y applied after --norm")
    ap.add_argument("--scale-flags", default="lanczos")
    ap.add_argument("--band", type=int, default=0, help="caption band height in px")
    ap.add_argument("--audio-from", default="none", help="panel index to take audio from, or none")
    ap.add_argument("--highlight", type=int, default=-1, help="panel index with an accent band")
    ap.add_argument("--highlight-tag", default="", help="short tag drawn on the highlighted band")
    ap.add_argument("--crf", type=int, default=18)
    args = ap.parse_args(argv)

    panels = []
    for p in args.panel:
        if len(p) < 2 or len(p) > 3:
            ap.error('--panel takes PATH "Title" ["Subtitle"]')
        panels.append((p[0], no_money(p[1]), no_money(p[2]) if len(p) == 3 else ""))
    for path, _, _ in panels:
        if not os.path.isfile(path):
            ap.error(f"missing panel file: {path}")

    n = len(panels)
    w, h = parse_size(args.size)
    band = even(args.band or max(56, round(w * 0.075)))
    cols = args.cols or n
    rows = -(-n // cols)
    fps = Fraction(args.fps)
    sf = args.scale_flags

    tmp = tempfile.mkdtemp(prefix="cmp_labels_")
    try:
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
        for path, _, _ in panels:
            cmd += ["-i", path]
        for i, (_, title, sub) in enumerate(panels):
            lp = os.path.join(tmp, f"label_{i}.png")
            hl = i == args.highlight
            make_label(lp, w, band, title, sub, hl, args.highlight_tag if hl else "")
            cmd += ["-loop", "1", "-framerate", str(fps), "-i", lp]

        chains = []
        for i in range(n):
            f = []
            if args.norm:
                nw, nh = parse_size(args.norm)
                f.append(f"scale={nw}:{nh}:flags={sf}")
            if args.crop:
                f.append(f"crop={args.crop}")
            if args.timing == "index":
                f.append(f"setpts=N*{fps.denominator}/{fps.numerator}/TB")
            else:
                f.append(f"fps={fps.numerator}/{fps.denominator},setpts=PTS-STARTPTS")
            if args.fit == "stretch":
                f.append(f"scale={w}:{h}:flags={sf}")
            else:
                f.append(f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags={sf}")
                f.append(f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black")
            f += ["setsar=1", "format=yuv420p", f"pad={w}:{h + band}:0:{band}:color=black"]
            chains.append(f"[{i}:v]{','.join(f)}[p{i}]")
            chains.append(f"[{n + i}:v]format=yuv420p,setsar=1[l{i}]")
            chains.append(f"[p{i}][l{i}]overlay=0:0:shortest=1[v{i}]")

        if n == 1:
            chains.append("[v0]null[out]")
        else:
            cell_h = h + band
            layout = "|".join(f"{(i % cols) * w}_{(i // cols) * cell_h}" for i in range(n))
            fill = ":fill=black" if n < rows * cols else ""
            if n < rows * cols:
                # xstack sizes the canvas from the placed inputs, so pad the last
                # row out with an empty black cell to keep the grid rectangular.
                chains.append(f"color=c=black:s={w}x{cell_h}:r={fps.numerator}/{fps.denominator}[blank]")
                layout += f"|{(cols - 1) * w}_{(rows - 1) * cell_h}"
                ins = "".join(f"[v{i}]" for i in range(n)) + "[blank]"
                chains.append(f"{ins}xstack=inputs={n + 1}:layout={layout}:shortest=1{fill}[out]")
            else:
                ins = "".join(f"[v{i}]" for i in range(n))
                chains.append(f"{ins}xstack=inputs={n}:layout={layout}:shortest=1[out]")

        cmd += ["-filter_complex", ";".join(chains), "-map", "[out]"]
        if args.audio_from != "none":
            cmd += ["-map", f"{int(args.audio_from)}:a:0?", "-c:a", "aac", "-b:a", "160k", "-shortest"]
        if args.frames:
            cmd += ["-frames:v", str(args.frames)]
        cmd += ["-r", f"{fps.numerator}/{fps.denominator}",
                "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf),
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.out]
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        subprocess.run(cmd, check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(args.out)


if __name__ == "__main__":
    sys.exit(main())
