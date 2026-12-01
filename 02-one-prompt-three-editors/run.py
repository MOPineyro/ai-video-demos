#!/usr/bin/env python3
"""Demo 02: one prompt, three video editors, run in parallel.

Sends the same 5 s street clip and the prompt "make it a snowy night" to
three instruction-based video editors at once, times each one, downloads
the results and builds a labelled 2x2 grid.

  export FAL_KEY=...
  python3 run.py             # about 90 s wall clock
  python3 run.py --dry-run   # print the calls without running them
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fal_demo as fd  # noqa: E402

SOURCE = HERE / "input" / "crosswalk_5s_720p.mp4"
PROMPT = "make it a snowy night"

# key: (endpoint, extra arguments, output file, panel title)
EDITORS = {
    "flux3": ("blackforestlabs/flux-3/edit-video",
              {"prompt": PROMPT},
              "flux3_snowy_night.mp4", "FLUX 3 edit-video"),
    "gemini": ("google/gemini-omni-flash/v1.2/edit",
               {"prompt": PROMPT, "resolution": "720p"},
               "gemini_omni_flash_snowy_night.mp4", "Gemini Omni Flash v1.2 edit"),
    "kling": ("kling/v4/video-to-video/edit",
              # Kling refers to the input clip as @Video1 inside the prompt.
              {"prompt": f"@Video1 {PROMPT}", "resolution": "720p"},
              "kling_v4_snowy_night.mp4", "Kling v4 video-to-video edit"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.dry_run:
        fd.dry_run([{"endpoint": ep, "arguments": {"video_url": "<uploaded>", **a}}
                    for ep, a, *_ in EDITORS.values()])
        return
    fd.require_key()

    video_url = fd.upload(SOURCE)
    jobs = [(key, ep, {"video_url": video_url, **a}) for key, (ep, a, *_) in EDITORS.items()]
    results = fd.call_parallel(jobs)

    log, panels = [], ["--panel", SOURCE, "Original", "Toronto, Yonge and Dundas, 1280x720, CC0"]
    for key, (ep, _a, fname, title) in EDITORS.items():
        res, wall = results[key]
        if isinstance(res, Exception):
            log.append({"key": key, "endpoint": ep, "error": str(res), "wall_s": round(wall, 1)})
            continue
        fd.save_video(res, HERE / "output" / fname)
        log.append({"key": key, "endpoint": ep, "wall_s": round(wall, 1)})
        panels += ["--panel", HERE / "output" / fname, title, f"{ep}   {wall:.0f} s"]
    fd.write_log(HERE, log)

    fd.compare("--out", HERE / "output" / "comparison_grid.mp4",
               "--size", "960x540", "--cols", "2", "--fps", "24", "--timing", "index",
               "--frames", "120", "--audio-from", "0", *panels)


if __name__ == "__main__":
    main()
