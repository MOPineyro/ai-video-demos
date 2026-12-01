"""Helpers shared by the demo run.py scripts.

Each run.py keeps its fal endpoint IDs and arguments in plain sight and uses
these helpers only for the boring parts: checking FAL_KEY, uploading,
timing a call, downloading the result, writing a run log and rebuilding the
labelled comparison video.

Requires: pip install -r requirements.txt   (fal-client)
"""
import concurrent.futures
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"


def require_key():
    if not os.environ.get("FAL_KEY"):
        sys.exit("FAL_KEY is not set. Create a key at https://fal.ai/dashboard/keys "
                 "and run: export FAL_KEY=...")


def upload(path):
    """Upload a local file to fal storage and return its URL."""
    import fal_client

    path = Path(path)
    t0 = time.time()
    url = fal_client.upload_file(str(path))
    print(f"uploaded {path.name} ({path.stat().st_size / 1e6:.1f} MB) in {time.time() - t0:.1f} s")
    return url


def call(endpoint, arguments, label=None):
    """Run one fal job through the queue and wait for it.

    Returns (result_dict, wall_seconds). Wall time includes queue wait.
    """
    import fal_client

    tag = label or endpoint

    def on_update(update):
        if isinstance(update, fal_client.InProgress):
            for entry in update.logs or []:
                msg = entry.get("message", "") if isinstance(entry, dict) else str(entry)
                if msg:
                    print(f"  [{tag}] {msg}")

    print(f"submitting {endpoint}")
    t0 = time.time()
    result = fal_client.subscribe(endpoint, arguments=arguments, with_logs=True,
                                  on_queue_update=on_update)
    wall = time.time() - t0
    print(f"done {endpoint} in {wall:.1f} s")
    return result, wall


def call_parallel(jobs):
    """Run several fal jobs at once.

    jobs: list of (key, endpoint, arguments). Returns {key: (result, wall_s)}.
    A failed job is returned as {key: (Exception, wall_s)} so the others still finish.
    """
    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        t0 = time.time()
        futures = {pool.submit(call, ep, args, key): key for key, ep, args in jobs}
        for fut in concurrent.futures.as_completed(futures):
            key = futures[fut]
            try:
                out[key] = fut.result()
            except Exception as exc:  # report and keep going
                print(f"FAILED {key}: {exc}")
                out[key] = (exc, time.time() - t0)
    return out


def call_with_retry(endpoint, arguments, label=None, attempts=2):
    """Stop and skip a step that errors twice."""
    last = None
    for i in range(attempts):
        try:
            return call(endpoint, arguments, label)
        except Exception as exc:
            last = exc
            print(f"attempt {i + 1}/{attempts} failed for {endpoint}: {exc}")
    raise RuntimeError(f"{endpoint} failed {attempts} times, skipping: {last}")


def download(url, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url) as resp, open(dest, "wb") as f:
        while chunk := resp.read(1 << 20):
            f.write(chunk)
    print(f"saved {dest} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


def save_video(result, dest):
    return download(result["video"]["url"], dest)


def write_log(demo_dir, entries):
    """Write output/run_log.json. Steps from an earlier run whose endpoint is
    not in this run are kept, so a --from-step rerun keeps the step 1 record."""
    path = Path(demo_dir) / "output" / "run_log.json"
    entries = [{k: v for k, v in e.items() if "cost" not in k} for e in entries]
    new_eps = {e.get("endpoint") for e in entries}
    old = load_log(demo_dir).get("steps", [])
    kept = [s for s in old if s.get("endpoint") not in new_eps and "status" not in s]
    log = {"run_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "steps": kept + entries}
    path.write_text(json.dumps(log, indent=2) + "\n")
    print(f"wrote {path}")


def compare(*args):
    """Build a labelled comparison MP4 with tools/compare.py (see its --help)."""
    subprocess.run([sys.executable, "-I", str(TOOLS / "compare.py"), *map(str, args)], check=True)


def metrics(*args):
    """Score videos against a reference with tools/metrics.py (PSNR and SSIM)."""
    subprocess.run([sys.executable, "-I", str(TOOLS / "metrics.py"), *map(str, args)], check=True)


def load_log(demo_dir):
    path = Path(demo_dir) / "output" / "run_log.json"
    return json.loads(path.read_text()) if path.exists() else {}


def log_seconds(demo_dir, endpoint):
    """fal time for an endpoint from run_log.json, as a caption string like '137 s'."""
    for s in load_log(demo_dir).get("steps", []):
        if s.get("endpoint") == endpoint:
            t = s.get("duration_s", s.get("wall_s"))
            if t is not None:
                return f"{t:.0f} s"
    return ""


def probe_duration(path, stream="v:0"):
    """Duration in seconds of one stream (default: first video stream)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream,
                          "-show_entries", "stream=duration", "-of", "default=nk=1:nw=1", str(path)],
                         check=True, capture_output=True, text=True).stdout.split()
    return float(out[0])


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def dry_run(plan):
    print("Dry run. Nothing is uploaded or run. Planned fal calls:")
    for step in plan:
        print(json.dumps(step, indent=2))
