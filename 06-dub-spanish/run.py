#!/usr/bin/env python3
"""Demo 06: dub a 10 s English talking head into Spanish with veed/dubbing.

veed/dubbing translates the speech, clones the voice and re-syncs the lips.
The comparison video plays twice: first with the English audio, then with
the Spanish audio, so the room can hear both against the same picture.

  export FAL_KEY=...
  python3 run.py             # Spanish (default)
  python3 run.py --lang fr   # any target language the endpoint supports
  python3 run.py --dry-run
"""
import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fal_demo as fd  # noqa: E402

SOURCE = HERE / "input" / "talking_head_10s_en.mp4"   # 1920x1080, 23.976 fps, 10.43 s
ENDPOINT = "veed/dubbing"
LANG_NAMES = {"es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese", "ja": "Japanese"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="es", help="target language code")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    arguments = {"target_language": args.lang, "source_language": "en"}
    if args.dry_run:
        fd.dry_run([{"endpoint": ENDPOINT, "arguments": {"video_url": "<uploaded>", **arguments}}])
        return
    fd.require_key()

    res, wall = fd.call_with_retry(ENDPOINT, {"video_url": fd.upload(SOURCE), **arguments})
    dubbed = fd.save_video(res, HERE / "output" / f"talking_head_10s_{args.lang}.mp4")
    fd.write_log(HERE, [{"endpoint": ENDPOINT, "wall_s": round(wall, 1), **arguments}])
    build_comparison(dubbed, args.lang, f"{ENDPOINT}, target {args.lang}   {wall:.0f} s")


def build_comparison(dubbed, lang, subtitle):
    name = LANG_NAMES.get(lang, lang)
    out = HERE / "output" / f"comparison_en_then_{lang}.mp4"
    # The dub comes back at 25 fps, so resample both by timestamp (pts timing).
    common = ["--size", "960x540", "--cols", "2", "--fps", "25", "--timing", "pts",
              "--highlight-tag", "AUDIO ON"]
    src = "NASA public-domain interview, 10.4 s"
    with tempfile.TemporaryDirectory() as tmp:
        p1, p2 = Path(tmp) / "p1.mp4", Path(tmp) / "p2.mp4"
        fd.compare("--out", p1, *common, "--audio-from", "0", "--highlight", "0",
                   "--panel", SOURCE, "Pass 1: original English", src,
                   "--panel", dubbed, f"{name} dub (muted)", subtitle)
        fd.compare("--out", p2, *common, "--audio-from", "1", "--highlight", "1",
                   "--panel", SOURCE, "Original English (muted)", src,
                   "--panel", dubbed, f"Pass 2: {name} dub", subtitle)
        # Join by re-encoding, not with the concat demuxer and -c copy: the dub's
        # audio is 44.1 kHz mono and the source is 48 kHz stereo, so a stream copy
        # garbles or drops the second half's audio. Each half's audio is brought to
        # 48 kHz stereo, loudness-normalized to -16 LUFS so it carries in a room,
        # and padded or trimmed to its half's exact video length.
        parts = []
        for i, p in enumerate((p1, p2)):
            dur = fd.probe_duration(p, "v:0")
            parts.append(f"[{i}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                         f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,"
                         f"apad,atrim=0:{dur:.6f},asetpts=PTS-STARTPTS[a{i}]")
            parts.append(f"[{i}:v:0]setpts=PTS-STARTPTS[v{i}]")
        graph = ";".join(parts) + ";[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
        fd.ffmpeg("-i", p1, "-i", p2, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                  "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                  "-r", "25", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                  "-movflags", "+faststart", out)
    print(out)


if __name__ == "__main__":
    main()
