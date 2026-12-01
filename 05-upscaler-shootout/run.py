#!/usr/bin/env python3
"""Demo 05: upscaler shootout with a known ground truth.

A 1080p clip is downscaled to 854x480 with ffmpeg. Four fal upscalers bring
it back to 1080p in parallel, plus a local ffmpeg bicubic baseline. Every
result is scored against the real 1080p frames with ffmpeg PSNR and SSIM,
then shown in a labelled 3x2 grid and a 1:1 pixel zoom grid.

  export FAL_KEY=...
  python3 run.py             # about 3 min (SeedVR2 is the slow one)
  python3 run.py --dry-run
  python3 run.py --metrics-only   # no fal calls; rescore and rebuild grids
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fal_demo as fd  # noqa: E402

GROUND_TRUTH = HERE / "input" / "ground_truth_1080p.mp4"   # 1920x1080, 23.976 fps, 120 frames
DEGRADED = HERE / "input" / "degraded_480p.mp4"           # 854x480 lanczos downscale
OUT = HERE / "output"
BICUBIC = OUT / "ffmpeg_bicubic_1080p.mp4"

# key: (endpoint, arguments, output file, panel title)
UPSCALERS = {
    "flashvsr": ("openimaginglab/flashvsr-plus",
                 {"upscale_factor": 2.25, "model": "turbo", "preserve_audio": False},
                 "flashvsr_plus.mp4", "FlashVSR+ (turbo)"),
    "seedvr2": ("fal-ai/seedvr/upscale/video",
                {"upscale_mode": "target", "target_resolution": "1080p"},
                "seedvr2.mp4", "SeedVR2"),
    "proteus": ("topaz/upscale/video/precision",
                {"model": "Proteus", "upscale_factor": 2.25, "H264_output": True},
                "topaz_proteus.mp4", "Topaz Proteus (precision)"),
    "starlight": ("topaz/upscale/video/generative",
                  {"model": "Starlight Precise 2.6", "upscale_factor": 2.25, "H264_output": True},
                  "topaz_starlight.mp4", "Topaz Starlight Precise 2.6"),
}


def make_inputs():
    if not DEGRADED.exists():
        fd.ffmpeg("-i", GROUND_TRUTH, "-vf", "scale=854:480:flags=lanczos,setsar=1", "-an",
                  "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", DEGRADED)
    t0 = time.time()
    fd.ffmpeg("-i", DEGRADED, "-vf", "scale=1920:1080:flags=bicubic,setsar=1", "-an",
              "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-movflags", "+faststart", BICUBIC)
    return time.time() - t0


def score_and_grid(walls):
    cands = [("ffmpeg bicubic (local baseline)", BICUBIC)]
    cands += [(title, OUT / fname) for _ep, _a, fname, title in UPSCALERS.values()
              if (OUT / fname).exists()]
    metric_args = ["--ref", GROUND_TRUTH, "--json", OUT / "metrics.json", "--md", OUT / "metrics.md"]
    for label, path in cands:
        metric_args += ["--cand", label, path]
    fd.metrics(*metric_args)
    scores = {r["path"]: r for r in json.loads((OUT / "metrics.json").read_text())["results"]}

    def sub(path, extra):
        r = scores[str(path)]
        return f'PSNR {r["psnr_avg"]:.2f} dB  SSIM {r["ssim_all"]:.3f}  {extra}'

    panels = ["--panel", GROUND_TRUTH, "Ground truth 1080p", "Reference. Upscalers got an 854x480 copy",
              "--panel", BICUBIC, "ffmpeg bicubic (local)", sub(BICUBIC, "under 1 s")]
    for key, (_ep, _a, fname, title) in UPSCALERS.items():
        path = OUT / fname
        if path.exists():
            wall = walls.get(key)
            t = f"{wall:.0f} s" if wall else ""
            panels += ["--panel", path, title, sub(path, t)]
    common = ["--size", "640x360", "--cols", "3", "--fps", "24000/1001", "--timing", "index",
              "--frames", "120"]
    fd.compare("--out", OUT / "comparison_grid.mp4", *common, *panels)
    # 1:1 pixels from the 1080p frame: Shoppers Drug Mart, Yonge St and AMC IMAX signs.
    fd.compare("--out", OUT / "comparison_zoom_1to1.mp4", *common,
               "--norm", "1920x1080", "--crop", "640:360:1180:150", *panels)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--metrics-only", action="store_true")
    args = ap.parse_args()

    if args.dry_run:
        fd.dry_run([{"endpoint": ep, "arguments": {"video_url": "<uploaded 854x480>", **a}}
                    for ep, a, *_ in UPSCALERS.values()])
        return
    if args.metrics_only:
        make_inputs()
        # Reuse fal processing times from the last logged run for the labels.
        steps = fd.load_log(HERE).get("steps", [])
        walls = {s["key"]: s.get("duration_s", s.get("wall_s")) for s in steps if "endpoint" in s}
        score_and_grid(walls)
        return
    fd.require_key()

    bicubic_s = make_inputs()
    video_url = fd.upload(DEGRADED)
    jobs = [(key, ep, {"video_url": video_url, **a}) for key, (ep, a, *_) in UPSCALERS.items()]
    results = fd.call_parallel(jobs)

    log, walls = [{"key": "bicubic", "tool": "ffmpeg scale flags=bicubic", "wall_s": round(bicubic_s, 2)}], {}
    for key, (ep, _a, fname, _t) in UPSCALERS.items():
        res, wall = results[key]
        if isinstance(res, Exception):
            log.append({"key": key, "endpoint": ep, "error": str(res)})
            continue
        fd.save_video(res, OUT / fname)
        walls[key] = wall
        log.append({"key": key, "endpoint": ep, "wall_s": round(wall, 1)})
    fd.write_log(HERE, log)
    score_and_grid(walls)


if __name__ == "__main__":
    main()
