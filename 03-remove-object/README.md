# 03 Remove a person from a street clip

Status: ran, but the removal failed. The job completed without errors, but the man is still visible as a smeared ghost. Use this as the failure example in the talk, or re-run with a shorter mask prompt first (see below).

## What it shows

A pedestrian in a black t-shirt and jeans walks across a busy Toronto crosswalk. The model is asked to find that person from a text description and paint them out of every frame, including side effects such as the shadow.

## Model ID

| Endpoint | Arguments beyond `video_url` |
|---|---|
| `fal-ai/void-video-inpainting` | `mask_prompt: "the man in the black t-shirt and jeans walking across the crosswalk"`, `prompt: "a busy city intersection with a zebra crosswalk in afternoon sunlight, cars passing, storefronts in the background"`, `num_frames: 117`, `seed: 1163306479` |

The endpoint works in two stages: SAM 3 builds a mask from `mask_prompt`, then the VOID model inpaints the masked area. The endpoint ID was confirmed on fal before the run. No model was substituted.

## Runtime

| Item | Value |
|---|---|
| fal processing time | 55 s (mask 11 s, inpainting pass 33 s, the rest is load and encode) |
| Wall clock | 121 s (66 s of queue wait) |

## What happened

- The pedestrian isn't removed. A blurred, semi-transparent figure stays in place for the whole clip.
- The whole frame gets softer, not only the masked area. Compared to the input, the output scores only 27.9 dB PSNR, so it changed a lot of pixels that should have stayed the same.
- The likely cause is the long mask prompt. SAM-style segmenters work best with a short noun phrase. If the mask is wrong or empty, the inpainter has nothing correct to fill. This isn't verified: no second run was made.

## Files

- `input/crosswalk_pedestrian_5s_720p.mp4`: 5 s, 1280x720, 23.976 fps, 119 frames.
- `output/void_pedestrian_removed.mp4`: the result. It's tagged as 12 fps, but frame N matches input frame N, so the comparisons line frames up by index.
- `output/comparison_side_by_side.mp4`: the comparison to show. Before and after, full frame.
- `output/comparison_zoom.mp4`: the right half of the frame at 1.5x, where the man walks, so the ghosting is easy to see.
- `output/run_log.json`: request ID, seed, model timings.

## Re-run

```bash
export FAL_KEY=...
python3 run.py --dry-run
python3 run.py --mask-prompt "man in black t-shirt" --out void_short_mask.mp4   # keeps the old result
python3 run.py                                                                  # exact pre-rendered settings
```

With `--out` set to a new name, the comparisons are written as `comparison_side_by_side_void_short_mask.mp4` and `comparison_zoom_void_short_mask.mp4`, so the failed run stays available.

## Source and license

Same source as demo 02: "Diagonal crosswalk at Yonge & Dundas" by Raysonho @ Open Grid Scheduler / Grid Engine, CC0, Wikimedia Commons file `DiagonalCrosswalkYongeDundas.webm`. Cut between 10.5 s and 15.5 s and scaled to 1280x720.

## Talking point

"Object removal is two models chained together, a segmenter and an inpainter, and when the first one misreads your prompt, the second one confidently paints a ghost."
