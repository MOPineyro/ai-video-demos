# 02 One prompt, three video editors

Status: complete.

## What it shows

The same 5 s street clip and the same prompt, "make it a snowy night", go to three instruction-based video editors at the same time. The 2x2 grid shows the original and all three results side by side, so the room can see how differently each model reads the same instruction.

## Model IDs

| Editor | Endpoint | Arguments beyond `video_url` |
|---|---|---|
| FLUX 3 | `blackforestlabs/flux-3/edit-video` | `prompt` |
| Gemini Omni Flash 1.2 | `google/gemini-omni-flash/v1.2/edit` | `prompt`, `resolution: "720p"` |
| Kling 4.0 | `kling/v4/video-to-video/edit` | `prompt: "@Video1 make it a snowy night"`, `resolution: "720p"` |

Kling needs the input clip named as `@Video1` inside the prompt. All three endpoint IDs were confirmed on fal before the run. No model was substituted.

## Runtime

All three ran in parallel, so the total wall clock is the slowest job, about 89 s.

| Editor | fal processing time | Wall clock |
|---|---|---|
| FLUX 3 | 40 s | 40 s |
| Gemini Omni Flash 1.2 | 56 s | 56 s |
| Kling 4.0 | 89 s | 89 s |

## What each model did

- FLUX 3: true night, wet reflective streets, snow piled at the edges, very little snow falling. The motion of the original clip is kept.
- Gemini: more dusk than night, with almost no snow. It rewrote the signs into garbled text and added people and a bus that aren't in the original, so the action no longer matches.
- Kling: blue-hour light and a real dusting of snow. This is the closest to "snowy". Every car and pedestrian moves exactly as in the original.

## Files

- `input/crosswalk_5s_720p.mp4`: 5 s, 1280x720, with street audio.
- `output/flux3_snowy_night.mp4`, `output/gemini_omni_flash_snowy_night.mp4`, `output/kling_v4_snowy_night.mp4`: the three results.
- `output/comparison_grid.mp4`: the comparison to show. 2x2 grid (original, FLUX, Gemini, Kling), each panel labelled with the model and its processing time. It plays the original street audio.
- `output/run_log.json`: request IDs, seeds, timings.

## Re-run

```bash
export FAL_KEY=...
python3 run.py --dry-run   # print the three calls, run nothing
python3 run.py             # about 90 s
```

## Source and license

"Diagonal crosswalk at Yonge & Dundas", Toronto, by Raysonho @ Open Grid Scheduler / Grid Engine. CC0 (public domain dedication), Wikimedia Commons file `DiagonalCrosswalkYongeDundas.webm`. Cut between 0 s and 5 s and scaled to 1280x720.

## Talking point

"Same clip, same five words, three models: one gave us night, one gave us snow, and one quietly added people who were never there, so 'edit' doesn't always mean 'keep my footage'."
