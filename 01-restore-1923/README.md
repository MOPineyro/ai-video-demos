# 01 Restore a 1923 film clip

Status: complete.

## What it shows

The clock scene from *Safety Last!* (1923), a black-and-white silent film, goes through an AI restoration chain:

1. Colorize the black-and-white frames.
2. Upscale 2x with a generative model built for archival footage.
3. Interpolate the 24 fps result to 60 fps.

The pipeline keeps every intermediate in `output/` so you can show each stage.

## Model IDs

| Step | Endpoint | Settings |
|---|---|---|
| 1 | `fal-ai/ltx-2.3-quality/colorization` | 720p (comes back 896x512), 145 frames, 24 fps, no audio, seed 3873690965 |
| 2 | `topaz/upscale/video/generative` | `model: "Starlight Mini"`, `upscale_factor: 2` (896x512 to 1792x1024) |
| 3 | `topaz/interpolate/video` | `model: "Apollo"`, `target_fps: 60` |

All three endpoint IDs were confirmed on fal before the run. No model was substituted.

## Runtime

| Step | fal processing time | Wall clock (submit to result) |
|---|---|---|
| Colorize | 137 s | 208 s (71 s of queue wait) |
| Starlight Mini 2x | 4,390 s (73 min) | 4,391 s |
| Apollo 60 fps | 37 s | 37 s |

The upscale is the slow step: 73 minutes for a 6 s clip.

## Files

- `input/safety_last_6s_original.mp4`: the raw 6 s cut, 960x480 as published on archive.org.
- `input/safety_last_6s_24fps_16x9.mp4`: the model input, cropped to 854x480 (16:9) and resampled to 24 fps, 145 frames.
- `output/step1_colorized_720p.mp4`: the colorized result, 896x512, 24 fps.
- `output/step2_starlight_mini_2x.mp4`: the 2x upscale, 1792x1024, 24 fps.
- `output/step3_apollo_60fps.mp4`: the final result, 1792x1024, 60 fps, 360 frames.
- `output/comparison_original_vs_restored_60fps.mp4`: the comparison to show. The 1923 scan on the left and the result of all three steps on the right, labelled. 1920x612, 60 fps, 6.0 s, silent.
- `output/comparison_original_vs_colorized.mp4`: the colorize step on its own, at 24 fps. Original on the left, colorized on the right.
- `output/run_log.json`: request IDs, seed, timings.

## Re-run

```bash
export FAL_KEY=...
python3 run.py --dry-run       # print the three calls, run nothing
python3 run.py --from-step 2   # reuse the colorized clip, run upscale + interpolate
python3 run.py                 # everything from scratch; the upscale took 73 min here
```

## Notes

- The colors are believable: a navy suit, a grey stone wall, red brick and cream buildings down the street, red cars and trucks below. Around the 3 s mark, the hat that flies off briefly disappears and the head smears for a few frames. Point this out; the model is guessing at fast motion it can't see clearly. The upscale and the interpolation keep the smear.
- The colorizer only outputs fixed resolutions, so 854x480 comes back as 896x512. The comparisons scale both sides to the same panel size.
- If you want one call instead of two for steps 2 and 3, `topaz/upscale/video/generative` also accepts `target_fps`. The two-step version here shows each stage separately.

## Source and license

*Safety Last!* (1923, Hal Roach Studios, Harold Lloyd). Public domain in the US (published 1923). Downloaded from archive.org item `safety-last-1923_202610` (`Safety Last! (1923).mp4`). The cut starts at 3851 s, inside the clock-hanging sequence.

## Talking point

"Three API calls turned a 103-year-old black-and-white shot into color at 60 frames per second. Watch the hat at three seconds, though: the model is guessing at what it can't see."
