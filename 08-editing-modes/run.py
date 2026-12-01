#!/usr/bin/env python3
"""Demo 08: eight ways to edit or steer a video, one mode per folder.

  mode         endpoint                                           input
  inpaint      fal-ai/ltx-2.3-quality/inpaint                     crosswalk clip + mask clip
  outpaint     fal-ai/ltx-2.3-quality/outpaint                    crosswalk clip, 16:9 to 21:9
  ingredients  kling/v4/reference-to-video                        character image + lighthouse still
               fal-ai/ltx-2.3-quality/ingredient (for contrast)   the same two pasted on one sheet
  keyframes    fal-ai/ltx-2.3-22b/image-to-video                  first image + last image
  extend       fal-ai/ltx-2.3/extend-video                        pedestrian clip, 5 s more
  retake       fal-ai/ltx-2.3/retake-video                        talking head, 1.5 s to 4.0 s redone
  restyle      fal-ai/ltx-2.3-quality/reference-video-to-video    crosswalk clip + clay first frame
  camera       fal-ai/ltx-2.3-22b/image-to-video, camera_lora     lighthouse still

LTX 2.3 covers seven of the eight. Its ingredient endpoint takes a single
image, so true multi-reference runs on Kling v4 and the LTX sheet attempt is
kept next to it for contrast.

Prep before the mode calls: three FLUX 3 images (the character, the night
end frame and the clay first frame), a mask clip, the first crosswalk frame
and the ingredients sheet. All of them land in input/.

After the calls: one labelled before/after per mode in
<NN-mode>/output/comparison.mp4, then output/overview_grid.mp4 (every result
at once) and output/overview_montage.mp4 (every comparison in a row).

  export FAL_KEY=...
  python3 run.py                    # every mode, about 10 min wall clock
  python3 run.py --mode retake      # one mode, plus any prep it needs
  python3 run.py --dry-run          # print the planned calls, run nothing
  python3 run.py --build-only       # rebuild the comparisons from files on disk
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import fal_demo as fd  # noqa: E402

IN = HERE / "input"
OUT = HERE / "output"
SEED = 20261201

# Source media, copied from earlier demos.
SOURCES = {
    "crosswalk": IN / "crosswalk_5s_720p.mp4",              # 02-one-prompt-three-editors
    "pedestrian": IN / "crosswalk_pedestrian_5s_720p.mp4",  # 03-remove-object
    "talking": IN / "talking_head_5s_1080p.mp4",            # 04-relight-reframe
    "still": IN / "lighthouse_still.png",                   # 07-image-to-video (its FLUX still)
}
# Made locally with ffmpeg or PIL (see make_mask, make_frame0, make_sheet).
MASK = IN / "sign_mask_5s_720p.mp4"
FRAME0 = IN / "crosswalk_frame0.png"
SHEET = IN / "ingredients_sheet.png"

# ---------------------------------------------------------------------------
# Prep images made with FLUX 3. "<name>" in any argument is replaced with the
# fal URL of that input just before the call.
# key: (endpoint, arguments, saved as, modes that need it)
FLUX_T2I = "blackforestlabs/flux-3/text-to-image"
FLUX_EDIT = "blackforestlabs/flux-3/edit-image"
FLUX = {
    "character": (FLUX_T2I, {
        "prompt": (
            "Full-body studio photograph of an elderly lighthouse keeper standing and facing the "
            "camera: short grey beard, weathered kind face, bright yellow raincoat and yellow rain "
            "hat, dark rubber boots, holding a brass storm lantern in his right hand. Plain light "
            "grey seamless background, even soft light, the whole figure in frame with space "
            "around it, sharp detail, photorealistic, no text."),
        "aspect_ratio": "2:3",
        "resolution": "1k",          # 832x1248
        "output_format": "png",
        "enable_prompt_expansion": False,
    }, "character_keeper.png", ("ingredients",)),
    "night_keyframe": (FLUX_EDIT, {
        "prompt": (
            "Keep the exact same framing, lighthouse, rocks, shoreline and composition. Change the "
            "time and weather to a stormy night: dark blue-black sky with heavy storm clouds, rain "
            "streaks, much bigger waves smashing on the rocks with tall white spray, no seagulls, "
            "and the lighthouse lamp shining brightly with a strong beam of light reaching out to "
            "the left across the sea. Photorealistic, no text."),
        "image_urls": ["<still>"],
        "aspect_ratio": "auto",
        "resolution": "1k",
        "output_format": "png",
        "enable_prompt_expansion": False,
    }, "lighthouse_night_keyframe.png", ("keyframes",)),
    "clay_frame0": (FLUX_EDIT, {
        "prompt": (
            "Turn this photo into a claymation stop-motion scene. Keep the exact same composition, "
            "camera angle, buildings, signs, cars and every person in the same place and pose. "
            "Everything is handmade from plasticine and modelling clay: soft rounded shapes, "
            "visible fingerprints and tool marks, slightly chunky proportions, bright saturated "
            "colors, miniature film set lighting."),
        "image_urls": ["<frame0>"],
        "aspect_ratio": "auto",
        "resolution": "1k",
        "output_format": "png",
        "enable_prompt_expansion": False,
    }, "crosswalk_frame0_clay.png", ("restyle",)),
}

# ---------------------------------------------------------------------------
# The modes. Each has its folder, the inputs it uploads, its fal calls and the
# layout of its comparison.
#   calls:  (log key, endpoint, arguments, output file in <dir>/output/)
#   panels: (file relative to this folder, title, subtitle). A subtitle of
#           "log:<key>" becomes that step's endpoint and fal time from
#           output/run_log.json. Images are held as video for the clip length.
# LTX takes 8k+1 frames: 113 is about 4.7 s and 121 about 5.0 s at 24 fps.
LTX_COMMON = {"generate_audio": False, "enable_prompt_expansion": False, "seed": SEED}

MODES = {
    "inpaint": {
        "dir": "01-inpaint",
        "uploads": ["crosswalk", "mask"],
        "calls": [("inpaint", "fal-ai/ltx-2.3-quality/inpaint", {
            "video_url": "<crosswalk>",
            "mask_video_url": "<mask>",   # white box over the store sign, black elsewhere
            "prompt": (
                "A bright red rectangular sign with a large white coffee cup icon and no lettering, "
                "mounted flat on the grey building facade above the store entrance, daylight, sharp "
                "detail, completely still."),
            "num_frames": 113,
            "frames_per_second": 24,
            **LTX_COMMON,
        }, "inpaint.mp4")],
        "panels": [
            ("input/crosswalk_5s_720p.mp4", "Original", "input clip"),
            ("input/sign_mask_5s_720p.mp4", "Mask", "white = area to repaint"),
            ("01-inpaint/output/inpaint.mp4", "Inpaint: repaint a masked area", "log:inpaint"),
        ],
        "frames": 113,
    },
    "outpaint": {
        "dir": "02-outpaint",
        "uploads": ["crosswalk"],
        "calls": [("outpaint", "fal-ai/ltx-2.3-quality/outpaint", {
            "video_url": "<crosswalk>",
            "prompt": (
                "The same busy downtown intersection seen wider: more glass office buildings, "
                "storefronts, traffic lights and pedestrians continue naturally on the left and "
                "right, same afternoon sunlight, same fixed camera."),
            "aspect_ratio": "21:9",
            "output_resolution": "720p",
            "num_frames": 113,
            "frames_per_second": 24,
            **LTX_COMMON,
        }, "outpaint.mp4")],
        "panels": [
            ("input/crosswalk_5s_720p.mp4", "Original 16:9", "input clip"),
            ("02-outpaint/output/outpaint.mp4", "Outpaint: widen 16:9 to 21:9", "log:outpaint"),
        ],
        "frames": 113,
        "fit": "pad",   # keep both shapes visible
    },
    "ingredients": {
        "dir": "03-ingredients",
        "uploads": ["still"],
        "calls": [
            # The pick: Kling v4 takes each reference as its own image, named @Image1 and @Image2.
            ("ingredients", "kling/v4/reference-to-video", {
                "prompt": (
                    "The elderly lighthouse keeper from @Image1, in his yellow raincoat and yellow "
                    "rain hat and carrying his brass storm lantern, walks slowly along the wet rocks "
                    "toward the camera, with the white lighthouse and the sunset sky from @Image2 "
                    "behind him. He swings the lantern, waves break on the rocks and throw up spray, "
                    "and his raincoat flaps in the wind. Cinematic, natural motion, one continuous "
                    "shot."),
                "image_urls": ["<character>", "<still>"],
                "duration": 5,
                "resolution": "720p",
                "aspect_ratio": "16:9",
            }, "ingredients.mp4"),
            # For contrast: LTX 2.3 ingredient takes one image, so both references share a sheet.
            # At the default reference_strength of 1.0 it replayed the sheet; 0.6 still did.
            ("ingredients_ltx", "fal-ai/ltx-2.3-quality/ingredient", {
                "image_url": "<sheet>",
                "prompt": (
                    "Reference sheet: an elderly lighthouse keeper with a short grey beard, a yellow "
                    "raincoat and yellow rain hat, black rubber boots, carrying a brass storm lantern; "
                    "and a white lighthouse on a dark rocky headland at sunset with waves breaking on "
                    "the rocks. Generated video: the lighthouse keeper walks slowly along the wet "
                    "rocks toward the camera, swinging the brass lantern, with the white lighthouse "
                    "and the pink and orange sunset sky behind him; waves break on the rocks and "
                    "throw up spray, and his raincoat flaps in the wind. Cinematic, natural motion, "
                    "one continuous shot."),
                "num_frames": 121,
                "frames_per_second": 24,
                "reference_strength": 0.6,
                **LTX_COMMON,
            }, "ingredients_ltx_sheet.mp4"),
        ],
        "panels": [
            ("input/character_keeper.png", "Ingredient 1: the character", "log:character"),
            ("input/lighthouse_still.png", "Ingredient 2: the place", "still from demo 07"),
            ("03-ingredients/output/ingredients_ltx_sheet.mp4", "LTX 2.3: both on one sheet",
             "log:ingredients_ltx"),
            ("03-ingredients/output/ingredients.mp4", "Ingredients: character + place",
             "log:ingredients"),
        ],
        "frames": 121,
        "fit": "pad",   # the character image is portrait
    },
    "keyframes": {
        "dir": "04-keyframes",
        "uploads": ["still"],
        "calls": [("keyframes", "fal-ai/ltx-2.3-22b/image-to-video", {
            "image_url": "<still>",
            "end_image_url": "<night_keyframe>",
            "prompt": (
                "The sunset fades into a stormy night: dark clouds roll in over the sky, rain starts "
                "to fall, the waves grow bigger and smash against the rocks with tall spray, the "
                "seagulls fly away, and the lighthouse lamp brightens and sends a strong beam of "
                "light out over the sea. Fixed camera, one continuous shot."),
            "video_size": {"width": 1280, "height": 704},
            "num_frames": 121,
            "fps": 24,
            **LTX_COMMON,
        }, "keyframes.mp4")],
        "panels": [
            ("input/lighthouse_still.png", "First frame", "still from demo 07"),
            ("input/lighthouse_night_keyframe.png", "Last frame", "log:night_keyframe"),
            ("04-keyframes/output/keyframes.mp4", "First + last frame: fill the motion between",
             "log:keyframes"),
        ],
        "frames": 121,
    },
    "extend": {
        "dir": "05-extend",
        "uploads": ["pedestrian"],
        "calls": [("extend", "fal-ai/ltx-2.3/extend-video", {
            "video_url": "<pedestrian>",
            "prompt": (
                "The man in the dark shirt keeps walking to the right across the crosswalk, cars "
                "keep driving through the intersection from left to right, other pedestrians wait "
                "and cross, same fixed street camera, sunny afternoon."),
            "duration": 5,
            "mode": "end",
        }, "extend.mp4")],
        "panels": [
            ("input/crosswalk_pedestrian_5s_720p.mp4", "Original 5 s", "last frame held"),
            ("05-extend/output/extend.mp4", "Extend: add 5 s to the end", "log:extend"),
        ],
        # The output keeps the source's 119 frames and adds new ones, but comes
        # back tagged 23 fps. Pairing frames by index keeps the two in step.
        "frames": 241,
        "timing": "index",
        "fps": "24000/1001",
        "hold": [0],    # hold the original's last frame while the extension plays
        "grid_from": 119,   # the overview grid shows only the added part
    },
    "retake": {
        "dir": "06-retake",
        "uploads": ["talking"],
        "calls": [("retake", "fal-ai/ltx-2.3/retake-video", {
            "video_url": "<talking>",
            "prompt": (
                "The same man keeps talking with the same face, glasses, maroon shirt and studio "
                "lighting. While he talks he turns his head, raises his hand and points over his "
                "shoulder at the big full moon on the screen behind him, then turns back to the "
                "camera."),
            "start_time": 1.5,
            "duration": 2.5,
            "retake_mode": "replace_video",   # keep the original audio
        }, "retake.mp4")],
        "panels": [
            ("input/talking_head_5s_1080p.mp4", "Original", "input clip, its audio plays"),
            ("06-retake/output/retake.mp4", "Retake: redo 1.5 s to 4.0 s", "log:retake"),
        ],
        # Same frames as the source, tagged 23 fps: pair them by index.
        "frames": 119,
        "timing": "index",
        "fps": "24000/1001",
        "audio_from": 0,
    },
    "restyle": {
        "dir": "07-restyle",
        "uploads": ["crosswalk"],
        "calls": [("restyle", "fal-ai/ltx-2.3-quality/reference-video-to-video", {
            "video_url": "<crosswalk>",
            "image_url": "<clay_frame0>",   # the first frame, already restyled by FLUX
            "prompt": (
                "A claymation stop-motion film of a busy city intersection: handmade plasticine "
                "people, cars, a bus and buildings with visible fingerprints and soft clay textures, "
                "bright saturated colors, miniature set lighting. Pedestrians walk across the "
                "crosswalk and cars drive past exactly as in the source video, same fixed camera."),
            "num_frames": 113,
            "frames_per_second": 24,
            **LTX_COMMON,
        }, "restyle.mp4")],
        "panels": [
            ("input/crosswalk_5s_720p.mp4", "Original", "input clip"),
            ("input/crosswalk_frame0_clay.png", "Style frame", "log:clay_frame0"),
            ("07-restyle/output/restyle.mp4", "Restyle: same motion, clay look", "log:restyle"),
        ],
        "frames": 113,
    },
    "camera": {
        "dir": "08-camera",
        "uploads": ["still"],
        "calls": [("camera", "fal-ai/ltx-2.3-22b/image-to-video", {
            "image_url": "<still>",
            "prompt": (
                "The camera rises smoothly straight up like a crane shot, revealing more of the "
                "sunset sky and clouds as the lighthouse and rocks sink lower in the frame. Waves "
                "keep rolling in and breaking on the rocks, the lighthouse lamp glows, seagulls "
                "glide. One continuous shot."),
            "camera_lora": "jib_up",
            "camera_lora_scale": 1,
            "video_size": {"width": 1280, "height": 704},
            "num_frames": 121,
            "fps": 24,
            **LTX_COMMON,
        }, "camera.mp4")],
        "panels": [
            ("input/lighthouse_still.png", "Input still", "still from demo 07"),
            ("08-camera/output/camera.mp4", "Camera control: jib up", "log:camera"),
        ],
        "frames": 121,
    },
}


# ---------------------------------------------------------------------------
# Prep

def make_mask():
    """White box over the store sign, black elsewhere, matching the crosswalk
    clip: 1280x720, 23.976 fps, 120 frames."""
    fd.ffmpeg("-f", "lavfi", "-i", "color=c=black:s=1280x720:r=24000/1001", "-frames:v", "120",
              "-vf", "drawbox=x=472:y=176:w=144:h=108:color=white:t=fill",
              "-c:v", "libx264", "-crf", "1", "-pix_fmt", "yuv420p", MASK)


def make_frame0():
    fd.ffmpeg("-i", SOURCES["crosswalk"], "-frames:v", "1", FRAME0)


def make_sheet():
    """The character on the left and the lighthouse on the right of one
    1536x896 white sheet, for the single-image LTX ingredient endpoint."""
    from PIL import Image

    w, h, m = 1536, 896, 16
    sheet = Image.new("RGB", (w, h), (255, 255, 255))
    ch = Image.open(IN / FLUX["character"][2]).convert("RGB")
    ph = h - 2 * m
    pw = round(ch.width * ph / ch.height)
    sheet.paste(ch.resize((pw, ph), Image.LANCZOS), (m, m))
    pl = Image.open(SOURCES["still"]).convert("RGB")
    x0 = m + pw + m
    lw = w - x0 - m
    lh = round(pl.height * lw / pl.width)
    sheet.paste(pl.resize((lw, lh), Image.LANCZOS), (x0, (h - lh) // 2))
    sheet.save(SHEET)


def fill(value, urls):
    """Replace "<name>" strings with urls[name], at any depth."""
    if isinstance(value, str) and value.startswith("<") and value.endswith(">"):
        return urls[value[1:-1]]
    if isinstance(value, list):
        return [fill(v, urls) for v in value]
    if isinstance(value, dict):
        return {k: fill(v, urls) for k, v in value.items()}
    return value


def run_jobs(jobs):
    """Run (key, endpoint, arguments) jobs in parallel; retry the failed ones once."""
    results = fd.call_parallel(jobs)
    failed = [j for j in jobs if isinstance(results[j[0]][0], Exception)]
    if failed:
        print(f"retrying once: {', '.join(k for k, *_ in failed)}")
        results.update(fd.call_parallel(failed))
    return results


def step(key, mode, ep, args, res, wall, output):
    entry = {"key": key, "mode": mode, "endpoint": ep, "wall_s": round(wall, 1)}
    if isinstance(res, Exception):
        return {**entry, "status": "failed", "error": str(res), "prompt": args.get("prompt")}
    return {**entry, "seed": res.get("seed", args.get("seed")), "prompt": args.get("prompt"),
            "output": output}


def save_log(entries):
    """Merge by key, so a --mode run keeps every other step's record."""
    steps = {s["key"]: s for s in fd.load_log(HERE).get("steps", [])}
    steps.update({e["key"]: e for e in entries})
    fd.write_log(HERE, list(steps.values()))


def run(modes):
    fd.require_key()
    log = []
    flux = {k: v for k, v in FLUX.items() if set(v[3]) & set(modes)}

    # Local prep, then uploads.
    if "inpaint" in modes:
        make_mask()
    if "clay_frame0" in flux:
        make_frame0()
    local = {**SOURCES, "mask": MASK, "frame0": FRAME0}
    need = {u for m in modes for u in MODES[m]["uploads"]}
    need |= {"still"} if "night_keyframe" in flux else set()
    need |= {"frame0"} if "clay_frame0" in flux else set()
    urls = {name: fd.upload(local[name]) for name in sorted(need)}

    # FLUX prep images.
    if flux:
        results = run_jobs([(k, ep, fill(a, urls)) for k, (ep, a, *_) in flux.items()])
        for k, (ep, a, fname, used_by) in flux.items():
            res, wall = results[k]
            log.append(step(k, used_by[0], ep, a, res, wall, f"input/{fname}"))
            if isinstance(res, Exception):
                continue
            urls[k] = res["images"][0]["url"]
            fd.download(urls[k], IN / fname)
    if "ingredients" in modes and "character" in urls:
        make_sheet()
        urls["sheet"] = fd.upload(SHEET)

    # The mode calls, all at once. A call whose input is missing is skipped.
    jobs, meta = [], {}
    for m in modes:
        for key, ep, a, fname in MODES[m]["calls"]:
            try:
                jobs.append((key, ep, fill(a, urls)))
            except KeyError as missing:
                log.append({"key": key, "mode": m, "endpoint": ep, "status": "skipped",
                            "error": f"input {missing} is missing"})
                continue
            meta[key] = (m, ep, a, fname)
    results = run_jobs(jobs) if jobs else {}
    for key, (m, ep, a, fname) in meta.items():
        res, wall = results[key]
        rel = f"{MODES[m]['dir']}/output/{fname}"
        log.append(step(key, m, ep, a, res, wall, rel))
        if not isinstance(res, Exception):
            fd.save_video(res, HERE / rel)
    save_log(log)


# ---------------------------------------------------------------------------
# Comparisons

def caption(key):
    """Endpoint id plus fal time for one step, e.g. 'fal-ai/ltx-2.3/extend-video   62 s'.
    Looked up by key rather than endpoint: the 22b image-to-video endpoint
    serves two modes here and FLUX edit runs twice."""
    for s in fd.load_log(HERE).get("steps", []):
        if s.get("key") == key:
            t = s.get("duration_s", s.get("wall_s"))
            return "   ".join(x for x in (s["endpoint"], f"{t:.0f} s" if t is not None else "") if x)
    return ""


def as_clip(path, frames, fps, tmp, hold):
    """Images become a held video of `frames` frames. With hold, a video keeps
    showing its last frame until it is `frames` long."""
    if path.suffix.lower() in (".png", ".jpg", ".jpeg"):
        clip = Path(tmp) / f"{path.stem}_held.mp4"
        # x264 needs even sides; the clay frame is 1360x765.
        fd.ffmpeg("-loop", "1", "-framerate", fps, "-i", path, "-frames:v", frames,
                  "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                  "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", clip)
        return clip
    if hold:
        clip = Path(tmp) / f"{path.stem}_held.mp4"
        fd.ffmpeg("-i", path, "-vf", f"tpad=stop_mode=clone:stop={frames}", "-frames:v", frames,
                  "-an", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", clip)
        return clip
    return path


def build_comparison(name):
    spec = MODES[name]
    panels = [(HERE / p, title, sub) for p, title, sub in spec["panels"]]
    missing = [str(p.relative_to(HERE)) for p, *_ in panels if not p.exists()]
    if missing:
        print(f"skipping {name} comparison, missing: {', '.join(missing)}")
        return
    fps, frames = spec.get("fps", "24"), spec["frames"]
    with tempfile.TemporaryDirectory() as tmp:
        args = []
        for i, (path, title, sub) in enumerate(panels):
            clip = as_clip(path, frames, fps, tmp, i in spec.get("hold", []))
            args += ["--panel", clip, title, caption(sub[4:]) if sub.startswith("log:") else sub]
        # pts timing resamples each panel by its own timestamps (the inputs are
        # 23.976 fps, most outputs 24). extend and retake use index instead.
        fd.compare("--out", HERE / spec["dir"] / "output" / "comparison.mp4",
                   "--size", "960x540", "--cols", "2", "--fps", fps,
                   "--timing", spec.get("timing", "pts"), "--fit", spec.get("fit", "stretch"),
                   "--frames", frames, "--audio-from", spec.get("audio_from", "none"), *args)


def build_overview():
    """Every result in a 3x3 grid, then every comparison back to back."""
    results = [(spec, HERE / spec["panels"][-1][0], spec["panels"][-1][1], spec["panels"][-1][2][4:])
               for spec in MODES.values()]
    results = [r for r in results if r[1].exists()]
    if results:
        with tempfile.TemporaryDirectory() as tmp:
            args = []
            for spec, path, title, key in results:
                if spec.get("grid_from"):
                    # Skip the source frames at the start of the extended clip.
                    clip = Path(tmp) / f"{path.stem}_added.mp4"
                    fd.ffmpeg("-i", path, "-vf",
                              f"trim=start_frame={spec['grid_from']},setpts=PTS-STARTPTS",
                              "-an", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", clip)
                    path = clip
                args += ["--panel", path, title, caption(key)]
            # Index timing: frame N of every result together. The two 23 fps
            # outputs hold 23.976 fps source frames, so this plays them at speed.
            fd.compare("--out", OUT / "overview_grid.mp4", "--size", "640x360", "--cols", "3",
                       "--fps", "24", "--timing", "index", "--fit", "pad", "--frames", "113",
                       *args)

    clips = [HERE / spec["dir"] / "output" / "comparison.mp4" for spec in MODES.values()]
    clips = [c for c in clips if c.exists()]
    if not clips:
        return
    inputs, chains = [], []
    for i, c in enumerate(clips):
        inputs += ["-i", c]
        chains.append(f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
                      f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=24,"
                      f"format=yuv420p[v{i}]")
        d = fd.probe_duration(c)
        if has_audio(c):
            chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,"
                          f"apad,atrim=0:{d:.3f}[a{i}]")
        else:
            chains.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d:.3f}[a{i}]")
    n = len(clips)
    chains.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
    # Re-encoded through the concat filter, since the comparisons differ in size.
    fd.ffmpeg(*inputs, "-filter_complex", ";".join(chains), "-map", "[v]", "-map", "[a]",
              "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
              "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", OUT / "overview_montage.mp4")


def has_audio(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                          "stream=index", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return bool(out.strip())


# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=list(MODES), help="run only this mode")
    ap.add_argument("--dry-run", action="store_true", help="print the planned calls, run nothing")
    ap.add_argument("--build-only", action="store_true",
                    help="no fal calls; rebuild comparisons and overviews from files on disk")
    args = ap.parse_args()
    modes = [args.mode] if args.mode else list(MODES)

    if args.dry_run:
        plan = [{"key": k, "endpoint": ep, "arguments": a}
                for k, (ep, a, _f, used_by) in FLUX.items() if set(used_by) & set(modes)]
        plan += [{"key": key, "mode": m, "endpoint": ep, "arguments": a}
                 for m in modes for key, ep, a, _f in MODES[m]["calls"]]
        fd.dry_run(plan)
        return
    if not args.build_only:
        run(modes)
    for m in modes:
        build_comparison(m)
    build_overview()


if __name__ == "__main__":
    main()
