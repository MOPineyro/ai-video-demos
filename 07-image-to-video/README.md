# 07 Image to video

Status: complete.

## What it shows

One still picture, a lighthouse on a rocky coast at dusk, goes to two image-to-video models with the same motion prompt at the same time. Each model turns it into a 5 s clip. The grid shows the still next to both clips, so the room can see what each model chose to move and what it left alone.

## Model IDs

| Step | Model | Endpoint | Arguments |
|---|---|---|---|
| 1. Make the still | FLUX 3 | `blackforestlabs/flux-3/text-to-image` | `prompt`, `aspect_ratio: "16:9"`, `resolution: "1k"` (1360x768), `output_format: "png"`, `enable_prompt_expansion: false` |
| 2. Animate it | MiniMax H3 Max | `minimax/h3-max/image-to-video` | `image_url`, `prompt`, `duration: 5`, `resolution: "768P"`, `prompt_expansion_mode: "disabled"`, `seed: 20261201` |
| 2. Animate it | Kling 4.0 | `kling/v4/image-to-video` | `start_image_url`, `prompt`, `duration: 5`, `resolution: "720p"` |

Why these two: H3 Max is fal's top pick for image-to-video right now, and Kling v4 is the newest Kling release. All three endpoint IDs were checked with a schema lookup on fal before the run. H3 Max has no 720p option and Kling v4 has no 768p option, so each ran at its closest setting. H3 Max prompt expansion is turned off so both models get exactly the same words.

## Prompts

Still (FLUX 3):

> Cinematic wide photograph of a tall white lighthouse on a dark rocky headland at dusk, its lamp glowing warm yellow. Big ocean waves roll in and break against the black rocks in the foreground, throwing up white spray and foam. Dramatic orange, pink and violet sunset sky with layered clouds, a few seagulls in the air, wet rocks catching the last light. Photorealistic, sharp detail, high contrast, strong clear silhouette, horizon in the upper third, no text.

Motion (same for both video models):

> Slow dolly-in toward the lighthouse. Waves roll in from the left and crash against the dark rocks, throwing white spray into the air that falls back as foam. The lighthouse lamp turns and its beam sweeps across the sky. The seagulls glide from left to right, the clouds drift slowly, and the tide pools ripple. Natural, continuous motion, no cuts.

## Runtime

The two video jobs ran in parallel, so step 2 took as long as the slower one, Kling, at about 4 min 48 s. The whole demo took about 5 min.

| Step | fal processing time | Wall clock (includes queue wait) |
|---|---|---|
| FLUX 3 still | 18 s | 18 s |
| MiniMax H3 Max | 6.5 s | 6.5 s |
| Kling 4.0 | 288 s | 288 s |

Times come from fal's request history. Neither video job waited in the queue.

## What each model did

- MiniMax H3 Max: a calm, steady shot. The waves roll in from the left and break on the rocks, the gulls glide left to right past the tower, and the camera eases forward a little. The lamp brightens and its glow shows up in the tide pool, but there's no sweeping beam. The rocks, the tower and the sky stay very close to the still.
- Kling 4.0: more drama. Waves slam into the rocks with tall bursts of spray, a flare of light shoots out from the lamp, and the gulls swing in close to the camera. By the end the surf has washed over the foreground rocks and the tide pool is gone, so the last frame drifts further from the still than H3 Max's does.

## Files

- `input/still.png`: the FLUX 3 still, 1360x768 PNG.
- `output/h3max_i2v.mp4`: MiniMax H3 Max, 5.2 s, 1344x768, 24 fps, with a soundtrack the model generated.
- `output/kling_v4_i2v.mp4`: Kling 4.0, 5.0 s, 1284x724, 24 fps, with a soundtrack the model generated.
- `output/comparison_grid.mp4`: the comparison to show. A 2x2 grid with the input still (held as video) at top left, H3 Max at top right, Kling at bottom left, and an empty bottom-right cell. Each panel is labelled with the model name, endpoint and fal processing time. 1920x1224, 24 fps, 5.0 s (cut to the shorter clip). It's silent, so neither model's soundtrack sways the room.
- `output/run_log.json`: request IDs, seeds and timings.
- `run.py`: the script that makes all of the above.

## Re-run

```bash
export FAL_KEY=...
python3 run.py --dry-run                 # print the three calls, run nothing
python3 run.py                           # new still, then both clips and the grid, about 5 min
python3 run.py --from-step 2             # keep input/still.png and animate it again
python3 run.py --from-step 2 --dry-run   # print only the two video calls
```

A full run replaces `input/still.png` with a new picture. FLUX 3 and Kling v4 take no seed, so a rerun gives different results. The grid is rebuilt at the end of every run.

## What to point at

- Start on the top-left panel: a still photo where nothing moves. Then look at the same picture coming alive in the other two panels.
- The waves and spray on the left: H3 Max rolls them in gently, Kling throws spray high into the air.
- The lamp: the prompt asked for a sweeping beam. H3 Max only brightens the lamp, while Kling gives a flare of light.
- The foreground: H3 Max keeps the rocks and the tide pool from the still, while Kling floods them with surf.
- The subtitles: 6 s for H3 Max against 288 s for Kling, for the same 5 s clip.

## Talking point

"One picture, one sentence of direction, two models. Both kept the lighthouse, the sky and the coastline where the photo put them. Kling went for drama and took almost five minutes. H3 Max gave a calmer, more faithful shot in about six seconds."
