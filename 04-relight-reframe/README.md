# 04 Relight a talking head, then reframe to 9:16

Status: complete.

## What it shows

1. Relight: an evenly lit studio interview gets new lighting copied from a reference image, a rendered sphere with a warm orange key light on the left and a cool blue rim light on the right. No 3D scene and no light rig; the lighting comes from one picture.
2. Reframe: the 16:9 relit clip becomes 9:16 for phones. The model generates new picture above and below the frame instead of cropping.

## Model IDs

| Step | Endpoint | Arguments beyond `video_url` |
|---|---|---|
| 1 | `minimax/h3-max/relight` | `reference_image_url` (the sphere PNG), `resolution: "768P"`, `aspect_ratio: "16:9"`, `seed: 2002234635` |
| 2 | `minimax/h3-max/reframe-video` | `aspect_ratio: "9:16"`, `resolution: "768p"` |

Both endpoint IDs were confirmed on fal before the run. No model was substituted.

## Runtime

| Step | fal processing time | Wall clock |
|---|---|---|
| Relight | 65 s | 65 s |
| Reframe | 27 s | 27 s |

## Files

- `input/talking_head_5s_1080p.mp4`: 5 s, 1920x1080, with audio.
- `input/lighting_sphere_warm_left_blue_rim.png`: the lighting reference. Made with `python3 tools/make_sphere.py 04-relight-reframe/input/lighting_sphere_warm_left_blue_rim.png`.
- `output/step1_relit_768p.mp4`: the relit clip, 1344x768. It comes back at 24 fps with 107 frames (about 4.5 s), which line up with the first 107 input frames.
- `output/step2_reframed_9x16.mp4`: the reframed clip, 768x1344, 24 fps, 107 frames, with audio.
- `output/comparison_relight.mp4`: the relight comparison to show. Before and after, labelled, with the original audio.
- `output/comparison_reframe_9x16.mp4`: the reframe comparison to show. The relit 16:9 clip letterboxed to 9:16 on the left and the reframed clip on the right, so the generated areas are easy to spot. 1080x1016, 4.4 s, with audio.
- `output/run_log.json`: request IDs, seeds, timings, and where the reframe placed the original picture.

## Re-run

```bash
export FAL_KEY=...
python3 run.py --dry-run
python3 run.py --from-step 2   # reframe only, reuses the relit clip
python3 run.py                 # both steps
```

## Notes

- The warm light on the left of the face and the blue edge on the right both match the sphere. The face, the mouth movement and the background layout are kept.
- The output is a little shorter than the input (4.5 s vs 5 s), so the comparison stops at 107 frames.
- In the reframe, the original picture sits in a 768x438 band in the middle of the 768x1344 frame. The ceiling panels and spotlight above it and the desk and hands below it are generated. None of them were in the shot.

## Source and license

NASA Goddard interview with Ernie Wright about a total lunar eclipse (NASA SVS 14791, "NASA Interview Opportunity: Watch A Red Moon Dance Across The Sky THIS Friday"). NASA video is public domain in the US. This isn't formally CC0, but it carries no copyright restrictions for this use. Wikimedia Commons file `NASA_Interview_Opportunity-_Watch_A_Red_Moon_Dance_Across_The_Sky_THIS_Friday_(SVS14791_-_Ernie_Wright_lunar_eclipse).webm`, cut between 18 s and 23 s.

## Talking point

"We changed the lighting of a filmed interview by handing the model a picture of a lit ball, which is how VFX artists have done light matching for decades, now in one 65-second API call. A second call, 27 seconds, made the clip vertical by generating a ceiling and a desk that were never filmed."
