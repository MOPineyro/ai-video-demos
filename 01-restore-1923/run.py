#!/usr/bin/env python3
"""Demo 01: restore a 1923 film clip in three fal steps.

  1. fal-ai/ltx-2.3-quality/colorization   black and white -> color (896x512)
  2. topaz/upscale/video/generative         Starlight Mini, 2x -> 1792x1024
  3. topaz/interpolate/video                Apollo, 24 fps -> 60 fps

Every intermediate is kept in output/. Use --from-step 2 or 3 to reuse the
files already on disk instead of running the earlier steps again.

  export FAL_KEY=...
  python3 run.py                 # all three steps
  python3 run.py --from-step 2   # reuse output/step1_colorized_720p.mp4
  python3 run.py --dry-run       # print the calls without running them
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fal_demo as fd  # noqa: E402

SOURCE = HERE / "input" / "safety_last_6s_24fps_16x9.mp4"   # 854x480, 24 fps, 145 frames
STEP1 = HERE / "output" / "step1_colorized_720p.mp4"
STEP2 = HERE / "output" / "step2_starlight_mini_2x.mp4"
STEP3 = HERE / "output" / "step3_apollo_60fps.mp4"

COLORIZE = ("fal-ai/ltx-2.3-quality/colorization", {
    "resolution": "720p",
    "num_frames": 145,            # whole clip: 145 frames / 24 fps = 6.04 s
    "frames_per_second": 24,
    "generate_audio": False,      # silent film, do not invent a soundtrack
    "seed": 3873690965,           # seed of the pre-rendered result
    "prompt": ("1920s city, a man in a dark suit and straw boater hat hangs from the hands "
               "of a large clock on the side of a tall brick building, busy street with cars "
               "and crowds far below, sunny day"),
})
UPSCALE = ("topaz/upscale/video/generative", {
    "model": "Starlight Mini",    # Topaz's model for archival footage
    "upscale_factor": 2,          # 896x512 -> 1792x1024
    "H264_output": True,
})
INTERPOLATE = ("topaz/interpolate/video", {
    "model": "Apollo",
    "target_fps": 60,
    "H264_output": True,
})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-step", type=int, default=1, choices=[1, 2, 3])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.dry_run:
        fd.dry_run([{"endpoint": e, "arguments": a} for e, a in (COLORIZE, UPSCALE, INTERPOLATE)])
        return
    fd.require_key()
    log = []

    if args.from_step <= 1:
        ep, a = COLORIZE
        res, wall = fd.call_with_retry(ep, {"video_url": fd.upload(SOURCE), **a})
        fd.save_video(res, STEP1)
        log.append({"step": 1, "endpoint": ep, "wall_s": round(wall, 1), "seed": res.get("seed")})
        step1_url = res["video"]["url"]
    else:
        step1_url = fd.upload(STEP1)

    if args.from_step <= 2:
        ep, a = UPSCALE
        res, wall = fd.call_with_retry(ep, {"video_url": step1_url, **a})
        fd.save_video(res, STEP2)
        log.append({"step": 2, "endpoint": ep, "wall_s": round(wall, 1)})
        step2_url = res["video"]["url"]
    else:
        step2_url = fd.upload(STEP2)

    ep, a = INTERPOLATE
    res, wall = fd.call_with_retry(ep, {"video_url": step2_url, **a})
    fd.save_video(res, STEP3)
    log.append({"step": 3, "endpoint": ep, "wall_s": round(wall, 1)})
    fd.write_log(HERE, log)
    build_comparisons()


def build_comparisons():
    out = HERE / "output"
    t1 = fd.log_seconds(HERE, COLORIZE[0])
    fd.compare("--out", out / "comparison_original_vs_colorized.mp4",
               "--size", "960x540", "--cols", "2", "--fps", "24", "--timing", "index",
               "--panel", SOURCE, "Before: Safety Last! (1923)", "Archive.org scan, black and white, 854x480, 24 fps",
               "--panel", STEP1, "After: colorized",
               ", ".join(x for x in ("fal-ai/ltx-2.3-quality/colorization", "896x512", t1) if x))
    if STEP3.exists():
        # Timestamps differ (24 vs 60 fps), so resample both by time.
        fd.compare("--out", out / "comparison_original_vs_restored_60fps.mp4",
                   "--size", "960x540", "--cols", "2", "--fps", "60", "--timing", "pts",
                   "--panel", SOURCE, "Before: 1923 scan", "854x480, 24 fps, black and white",
                   "--panel", STEP3, "After: colorized, Starlight Mini 2x, Apollo 60 fps",
                   "1792x1024, 60 fps")


if __name__ == "__main__":
    main()
