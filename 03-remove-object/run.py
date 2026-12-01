#!/usr/bin/env python3
"""Demo 03: remove a person from a street clip with VOID video inpainting.

fal-ai/void-video-inpainting segments the object named in mask_prompt
(with SAM 3) and then inpaints the masked region across all frames.

The pre-rendered result used the long mask_prompt below and did NOT remove
the man (he is ghosted, see README). A short noun phrase is the usual
advice for SAM-style segmenters, so try:

  export FAL_KEY=...
  python3 run.py --mask-prompt "man in black t-shirt"
  python3 run.py                                        # exact pre-rendered settings
  python3 run.py --dry-run
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fal_demo as fd  # noqa: E402

SOURCE = HERE / "input" / "crosswalk_pedestrian_5s_720p.mp4"   # 1280x720, 23.976 fps, 119 frames
ENDPOINT = "fal-ai/void-video-inpainting"
MASK_PROMPT = "the man in the black t-shirt and jeans walking across the crosswalk"
ARGS = {
    "prompt": ("a busy city intersection with a zebra crosswalk in afternoon sunlight, "
               "cars passing, storefronts in the background"),
    "num_frames": 117,
    "seed": 1163306479,
}
DEFAULT_OUT = "void_pedestrian_removed.mp4"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mask-prompt", default=MASK_PROMPT)
    ap.add_argument("--out", default=DEFAULT_OUT,
                    help="file name in output/ (use a new name to keep the old result)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    arguments = {"mask_prompt": args.mask_prompt, **ARGS}
    if args.dry_run:
        fd.dry_run([{"endpoint": ENDPOINT, "arguments": {"video_url": "<uploaded>", **arguments}}])
        return
    fd.require_key()

    res, wall = fd.call_with_retry(ENDPOINT, {"video_url": fd.upload(SOURCE), **arguments})
    result_path = fd.save_video(res, HERE / "output" / args.out)
    fd.write_log(HERE, [{"endpoint": ENDPOINT, "wall_s": round(wall, 1), "seed": res.get("seed"),
                         "mask_prompt": args.mask_prompt, "timings": res.get("timings")}])

    # VOID tags its output as 12 fps, but frame N matches input frame N,
    # so align by frame index at the source rate.
    common = ["--fps", "24000/1001", "--timing", "index", "--frames", "117", "--cols", "2"]
    suffix = "" if args.out == DEFAULT_OUT else "_" + Path(args.out).stem
    fd.compare("--out", HERE / "output" / f"comparison_side_by_side{suffix}.mp4", "--size", "960x540", *common,
               "--panel", SOURCE, "Before", f"mask_prompt: {args.mask_prompt}",
               "--panel", result_path, "After: VOID inpainting", f"{ENDPOINT}   {wall:.0f} s")
    fd.compare("--out", HERE / "output" / f"comparison_zoom{suffix}.mp4", "--size", "960x600",
               "--crop", "640:400:640:200", *common,
               "--panel", SOURCE, "Before (1.5x zoom, right half)", "Original pixels",
               "--panel", result_path, "After (1.5x zoom, right half)", ENDPOINT)


if __name__ == "__main__":
    main()
