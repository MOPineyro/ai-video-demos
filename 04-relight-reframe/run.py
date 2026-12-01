#!/usr/bin/env python3
"""Demo 04: relight a talking head, then reframe it from 16:9 to 9:16.

  1. minimax/h3-max/relight          new lighting taken from a sphere render
                                     (input/lighting_sphere_warm_left_blue_rim.png,
                                     made by tools/make_sphere.py)
  2. minimax/h3-max/reframe-video    16:9 -> 9:16 by generative outpainting

  export FAL_KEY=...
  python3 run.py                 # both steps
  python3 run.py --from-step 2   # reuse output/step1_relit_768p.mp4
  python3 run.py --dry-run
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fal_demo as fd  # noqa: E402

SOURCE = HERE / "input" / "talking_head_5s_1080p.mp4"
SPHERE = HERE / "input" / "lighting_sphere_warm_left_blue_rim.png"
STEP1 = HERE / "output" / "step1_relit_768p.mp4"
STEP2 = HERE / "output" / "step2_reframed_9x16.mp4"

RELIGHT = ("minimax/h3-max/relight", {
    "resolution": "768P",
    "aspect_ratio": "16:9",
    "seed": 2002234635,   # seed of the pre-rendered result
})
REFRAME = ("minimax/h3-max/reframe-video", {
    "aspect_ratio": "9:16",
    "resolution": "768p",
})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-step", type=int, default=1, choices=[1, 2])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.dry_run:
        fd.dry_run([{"endpoint": RELIGHT[0], "arguments": {"video_url": "<uploaded>",
                     "reference_image_url": "<uploaded sphere>", **RELIGHT[1]}},
                    {"endpoint": REFRAME[0], "arguments": {"video_url": "<step 1 result>", **REFRAME[1]}}])
        return
    fd.require_key()
    log = []

    if args.from_step <= 1:
        ep, a = RELIGHT
        res, wall = fd.call_with_retry(ep, {"video_url": fd.upload(SOURCE),
                                            "reference_image_url": fd.upload(SPHERE), **a})
        fd.save_video(res, STEP1)
        log.append({"step": 1, "endpoint": ep, "wall_s": round(wall, 1), "seed": res.get("seed")})
        relit_url = res["video"]["url"]
    else:
        relit_url = fd.upload(STEP1)

    ep, a = REFRAME
    res, wall = fd.call_with_retry(ep, {"video_url": relit_url, **a})
    fd.save_video(res, STEP2)
    log.append({"step": 2, "endpoint": ep, "wall_s": round(wall, 1), "seed": res.get("seed"),
                "placement": res.get("placement")})
    fd.write_log(HERE, log)
    build_comparisons()


def build_comparisons():
    out = HERE / "output"
    # Relight returns 107 frames at 24 fps; they match the first 107 input frames.
    fd.compare("--out", out / "comparison_relight.mp4",
               "--size", "960x540", "--cols", "2", "--fps", "24", "--timing", "index",
               "--frames", "107", "--audio-from", "1",
               "--panel", SOURCE, "Before: studio interview", "NASA public-domain interview, 1920x1080",
               "--panel", STEP1, "After: relit (warm key left, blue rim right)",
               "   ".join(x for x in ("minimax/h3-max/relight + sphere reference",
                                    fd.log_seconds(HERE, RELIGHT[0])) if x))
    if STEP2.exists():
        # Both panels are 9:16; the 16:9 relit clip is letterboxed so the
        # outpainted area of the reframe is easy to see.
        fd.compare("--out", out / "comparison_reframe_9x16.mp4",
                   "--size", "540x960", "--cols", "2", "--fps", "24", "--timing", "index",
                   "--fit", "pad", "--audio-from", "1",
                   "--panel", STEP1, "Before: relit 16:9", "letterboxed to 9:16",
                   "--panel", STEP2, "After: reframed 9:16",
                   "   ".join(x for x in ("minimax/h3-max/reframe-video",
                                        fd.log_seconds(HERE, REFRAME[0])) if x))


if __name__ == "__main__":
    main()
