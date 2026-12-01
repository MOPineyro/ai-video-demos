#!/usr/bin/env python3
"""Demo 07: one still, two image-to-video models, same motion prompt.

  1. blackforestlabs/flux-3/text-to-image   makes the 16:9 still
                                            (saved as input/still.png)
  2. minimax/h3-max/image-to-video  and     animate that still for 5 s with
     kling/v4/image-to-video                the same motion prompt, in parallel

Then a labelled three-panel comparison: the still (held for the clip
length), H3 Max and Kling v4.

  export FAL_KEY=...
  python3 run.py                 # both steps, about 5 min wall clock (Kling is the slow one)
  python3 run.py --from-step 2   # reuse input/still.png, animate it again
  python3 run.py --dry-run       # print the calls without running them
"""
import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fal_demo as fd  # noqa: E402

OUT = HERE / "output"

IMAGE_PROMPT = (
    "Cinematic wide photograph of a tall white lighthouse on a dark rocky headland at dusk, "
    "its lamp glowing warm yellow. Big ocean waves roll in and break against the black rocks "
    "in the foreground, throwing up white spray and foam. Dramatic orange, pink and violet "
    "sunset sky with layered clouds, a few seagulls in the air, wet rocks catching the last "
    "light. Photorealistic, sharp detail, high contrast, strong clear silhouette, horizon in "
    "the upper third, no text.")
IMAGE = ("blackforestlabs/flux-3/text-to-image", {
    "prompt": IMAGE_PROMPT,
    "aspect_ratio": "16:9",
    "resolution": "1k",          # 1360x768
    "output_format": "png",
    "enable_prompt_expansion": False,
})

MOTION_PROMPT = (
    "Slow dolly-in toward the lighthouse. Waves roll in from the left and crash against the "
    "dark rocks, throwing white spray into the air that falls back as foam. The lighthouse "
    "lamp turns and its beam sweeps across the sky. The seagulls glide from left to right, "
    "the clouds drift slowly, and the tide pools ripple. Natural, continuous motion, no cuts.")

# key: (endpoint, image argument name, extra arguments, output file, panel title)
ANIMATORS = {
    "h3max": ("minimax/h3-max/image-to-video", "image_url",
              {"prompt": MOTION_PROMPT, "duration": 5, "resolution": "768P",
               # Off so both models get exactly the same words.
               "prompt_expansion_mode": "disabled",
               "seed": 20261201},
              "h3max_i2v.mp4", "MiniMax H3 Max"),
    "kling": ("kling/v4/image-to-video", "start_image_url",
              {"prompt": MOTION_PROMPT, "duration": 5, "resolution": "720p"},
              "kling_v4_i2v.mp4", "Kling 4.0"),
}


def find_still():
    for ext in ("png", "jpg", "jpeg"):
        p = HERE / "input" / f"still.{ext}"
        if p.exists():
            return p
    sys.exit("no input/still.png or input/still.jpg; run without --from-step first")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-step", type=int, default=1, choices=[1, 2])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.dry_run:
        plan = [{"endpoint": IMAGE[0], "arguments": IMAGE[1]}] if args.from_step <= 1 else []
        plan += [{"endpoint": ep, "arguments": {img_arg: "<still>", **a}}
                 for ep, img_arg, a, *_ in ANIMATORS.values()]
        fd.dry_run(plan)
        return
    fd.require_key()
    log = []

    if args.from_step <= 1:
        ep, a = IMAGE
        res, wall = fd.call_with_retry(ep, a)
        image = res["images"][0]
        still = fd.download(image["url"], HERE / "input" / "still.png")
        log.append({"key": "still", "endpoint": ep, "wall_s": round(wall, 1),
                    "seed": res.get("seed"), "output": "input/still.png"})
        still_url = image["url"]
    else:
        still = find_still()
        still_url = fd.upload(still)

    jobs = [(key, ep, {img_arg: still_url, **a})
            for key, (ep, img_arg, a, *_) in ANIMATORS.items()]
    results = fd.call_parallel(jobs)
    for key, (ep, _img_arg, a, fname, _title) in ANIMATORS.items():
        res, wall = results[key]
        if isinstance(res, Exception):
            log.append({"key": key, "endpoint": ep, "error": str(res), "wall_s": round(wall, 1)})
            continue
        fd.save_video(res, OUT / fname)
        log.append({"key": key, "endpoint": ep, "wall_s": round(wall, 1),
                    "seed": res.get("seed", a.get("seed")), "output": f"output/{fname}"})
    fd.write_log(HERE, log)
    build_comparison(still)


def caption(ep):
    """Endpoint id plus fal time from run_log.json, e.g. 'kling/v4/image-to-video   288 s'."""
    return "   ".join(x for x in (ep, fd.log_seconds(HERE, ep)) if x)


def build_comparison(still):
    clips = [(OUT / fname, title, ep) for ep, _i, _a, fname, title in ANIMATORS.values()
             if (OUT / fname).exists()]
    # Both models returned 24 fps; stop at the shorter clip (Kling: 121 frames).
    frames = min(int(fd.probe_duration(p) * 24) for p, *_ in clips)
    with tempfile.TemporaryDirectory() as tmp:
        # Hold the still as a 24 fps video for the clip length so it sits in the grid.
        held = Path(tmp) / "still_held.mp4"
        fd.ffmpeg("-loop", "1", "-framerate", "24", "-i", still, "-frames:v", frames,
                  "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", held)
        panels = ["--panel", held, "Input still", caption(IMAGE[0])]
        for path, title, ep in clips:
            panels += ["--panel", path, title, caption(ep)]
        # 2x2 grid with one empty cell. pts timing resamples each panel by its
        # own timestamps, so a rerun that returns a different fps still lines up.
        fd.compare("--out", OUT / "comparison_grid.mp4",
                   "--size", "960x540", "--cols", "2", "--fps", "24", "--timing", "pts",
                   "--frames", frames, *panels)


if __name__ == "__main__":
    main()
