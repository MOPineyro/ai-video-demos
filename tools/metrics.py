#!/usr/bin/env python3
"""PSNR and SSIM of candidate videos against a reference, using ffmpeg.

Every candidate is scaled to the reference size (lanczos) and both streams
are re-timed by frame index, so frame N is always compared with frame N.
This matters because some upscalers return 24 fps or 1936x1088 instead of
23.976 fps and 1920x1080.

Usage:
  python3 -I tools/metrics.py --ref input/ground_truth_1080p.mp4 \
      --cand "FlashVSR+" output/flashvsr_plus.mp4 \
      --cand "SeedVR2" output/seedvr2.mp4 \
      --json output/metrics.json --md output/metrics.md
"""
import argparse
import json
import re
import subprocess
import sys


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
         "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames",
         "-of", "json", path],
        capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    return {"width": s["width"], "height": s["height"],
            "fps": s["r_frame_rate"], "frames": int(s["nb_read_frames"])}


def run_metric(ref, cand, w, h, frames, metric):
    norm = f"scale={w}:{h}:flags=lanczos,format=yuv420p,setsar=1,setpts=N/24/TB,trim=end_frame={frames}"
    graph = f"[0:v]{norm}[c];[1:v]{norm}[r];[c][r]{metric}"
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", cand, "-i", ref,
         "-filter_complex", graph, "-f", "null", "-"],
        capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr[-2000:])
    return res.stderr


def parse_psnr(text):
    m = re.search(r"PSNR y:([\d.]+) u:([\d.]+) v:([\d.]+) average:([\d.]+) min:([\d.]+) max:([\d.inf]+)", text)
    if not m:
        raise RuntimeError("could not parse PSNR output")
    return {"psnr_y": float(m[1]), "psnr_avg": float(m[4]), "psnr_min": float(m[5])}


def parse_ssim(text):
    m = re.search(r"SSIM Y:([\d.]+) .*?All:([\d.]+)", text)
    if not m:
        raise RuntimeError("could not parse SSIM output")
    return {"ssim_y": float(m[1]), "ssim_all": float(m[2])}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--cand", nargs=2, action="append", required=True, metavar=("LABEL", "PATH"))
    ap.add_argument("--json")
    ap.add_argument("--md")
    args = ap.parse_args(argv)

    ref = probe(args.ref)
    w, h = ref["width"], ref["height"]
    rows = []
    for label, path in args.cand:
        info = probe(path)
        frames = min(ref["frames"], info["frames"])
        row = {"label": label, "path": path, "native": f'{info["width"]}x{info["height"]}',
               "fps": info["fps"], "frames_compared": frames}
        row.update(parse_psnr(run_metric(args.ref, path, w, h, frames, "psnr")))
        row.update(parse_ssim(run_metric(args.ref, path, w, h, frames, "ssim")))
        rows.append(row)
        print(f'{label:28s} PSNR {row["psnr_avg"]:6.2f} dB (Y {row["psnr_y"]:6.2f})  '
              f'SSIM {row["ssim_all"]:.4f} (Y {row["ssim_y"]:.4f})  [{row["native"]}, {frames} frames]')

    result = {"reference": args.ref, "reference_size": f"{w}x{h}",
              "method": "ffmpeg psnr and ssim filters; candidates scaled to reference size "
                        "with lanczos, frames aligned by index (setpts=N/24/TB)",
              "results": rows}
    if args.json:
        with open(args.json, "w") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    if args.md:
        best_psnr = max(r["psnr_avg"] for r in rows)
        best_ssim = max(r["ssim_all"] for r in rows)
        lines = ["| Candidate | Native size | PSNR avg (dB) | PSNR Y (dB) | SSIM All | SSIM Y |",
                 "|---|---|---|---|---|---|"]
        for r in rows:
            p = f'{r["psnr_avg"]:.2f}' + (" (best)" if r["psnr_avg"] == best_psnr else "")
            s = f'{r["ssim_all"]:.4f}' + (" (best)" if r["ssim_all"] == best_ssim else "")
            lines.append(f'| {r["label"]} | {r["native"]} | {p} | {r["psnr_y"]:.2f} | {s} | {r["ssim_y"]:.4f} |')
        with open(args.md, "w") as f:
            f.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
