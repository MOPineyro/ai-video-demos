# fal demos for "Generative AI and AI Tools for Video Editing"

Eight before/after demos, each pre-rendered with fal models and each with a `run.py` that reproduces it, plus one toy diffusion example that runs on a CPU with no fal call. Every fal demo folder has `input/`, `output/`, `run.py` and a `README.md` with the model IDs, runtime and a talking point. The toy is in `00-toy-diffusion/` as a PyTorch script and a Colab notebook.

## Demos

| # | Demo | Status | Runtime | Best comparison video |
|---|---|---|---|---|
| 00 | Toy diffusion on two moons (PyTorch on a CPU, no fal call) | Complete | 2 to 3 s to train and sample on a laptop CPU | No video. The figures are in `00-toy-diffusion/toy_diffusion.ipynb` |
| 01 | Restore a 1923 film clip | Complete | Colorize 137 s, 2x upscale 4,390 s (73 min), 60 fps 37 s | `01-restore-1923/output/comparison_original_vs_restored_60fps.mp4` |
| 02 | One prompt, three editors | Complete | 89 s wall, 3 jobs in parallel (40, 56, 89 s) | `02-one-prompt-three-editors/output/comparison_grid.mp4` |
| 03 | Remove a person | Ran, but removal failed (ghosting) | 55 s processing, 121 s wall | `03-remove-object/output/comparison_zoom.mp4` |
| 04 | Relight, then reframe to 9:16 | Complete | Relight 65 s, reframe 27 s | `04-relight-reframe/output/comparison_relight.mp4` and `04-relight-reframe/output/comparison_reframe_9x16.mp4` |
| 05 | Upscaler shootout with PSNR/SSIM | Complete | 191 s wall, 4 jobs in parallel (11 to 191 s) | `05-upscaler-shootout/output/comparison_zoom_1to1.mp4` |
| 06 | Dub into Spanish | Complete (Spanish not checked by transcript) | 52 s | `06-dub-spanish/output/comparison_en_then_es.mp4` |
| 07 | Image to video, one still to two models | Complete | Still 18 s, then 2 jobs in parallel (6 s and 288 s) | `07-image-to-video/output/comparison_grid.mp4` |
| 08 | Eight editing modes | Complete | 48 to 154 s of processing per edit, about 10 min for a full run | `08-editing-modes/output/overview_grid.mp4` |

- Processing is fal's own job time. Wall is submit to result, including queue wait. Where the two differ by less than a few seconds, the table shows one number.
- Comparison videos for 02, 04 and 06 have sound, and so does the retake comparison in 08. The others are silent.
- All 25 endpoint IDs used here were confirmed on fal with a schema lookup before running.
- Demo 03's removal failed. A retry with a short mask prompt is the next thing to try, and it hasn't been run. From the demo folder: `python3 run.py --mask-prompt "man in black t-shirt" --out void_short_mask.mp4`.

## Order in the talk

1. 07 Image to video. One still sent to two models. It sets up the main idea of the talk: the same input comes back different from each model.
2. 08 Editing modes. The overview grid first, then the ingredients comparison. Eight controls, with the weak results left in.
3. 02 One prompt, three editors. It needs no explanation. Three models read the same five words very differently, and Gemini even adds people.
4. 01 Restore 1923. A 103-year-old shot in color at 60 fps. Point at the hat at 3 s to show the model is guessing.
5. 04 Relight, then reframe. Lighting copied from a picture of a ball, then the same clip made vertical with a generated ceiling and desk.
6. 05 Upscaler shootout, zoom grid. The plain ffmpeg resize wins on PSNR, and the best-looking AI result rewrites a store sign. Good place for "how do you measure this?"
7. 06 Spanish dub. The one to hear. The "AUDIO ON" label shows the room which track is playing.
8. 03 Remove object. The failure, kept in. Two chained models (segmenter, then inpainter), and the removal left a ghost. Leads into "always check the output".

If you want one live run, start `02-one-prompt-three-editors/run.py` before its slide (about 90 s) and cut to the pre-rendered grid if it's slow. Every other demo can be played straight from `output/`.

## Setup

```bash
pip install -r requirements.txt   # fal-client, pillow, numpy
export FAL_KEY=...                # from https://fal.ai/dashboard/keys
brew install ffmpeg               # any recent build; drawtext isn't needed
cd 02-one-prompt-three-editors && python3 run.py --dry-run
```

Every `run.py` supports `--dry-run`, which prints the exact fal calls without making them.

## Tools

- `tools/fal_demo.py`: shared helpers for the `run.py` scripts (upload, timed call, parallel calls, retry once then skip, download, run log).
- `tools/compare.py`: builds the labelled side-by-side and grid MP4s with ffmpeg. Labels are drawn as PNGs with Pillow, so ffmpeg doesn't need the drawtext filter.
- `tools/metrics.py`: PSNR and SSIM of one or more videos against a reference, with ffmpeg. Writes JSON and a markdown table.
- `tools/make_sphere.py`: renders the lighting-reference sphere for demo 04.
- `tools/prepare_inputs.sh`: downloads the source clips into `_downloads/` and cuts the inputs for demos 01 to 06 with ffmpeg.

## Sources and licenses

| Used in | Source | License |
|---|---|---|
| 01 | *Safety Last!* (1923), archive.org item `safety-last-1923_202610`, cut at 3851 s | Public domain (US, published 1923) |
| 02, 03, 05, 08 | "Diagonal crosswalk at Yonge & Dundas" by Raysonho @ Open Grid Scheduler / Grid Engine, Wikimedia Commons `DiagonalCrosswalkYongeDundas.webm` | CC0 |
| 04, 06, 08 | NASA Goddard interview with Ernie Wright, NASA SVS 14791, Wikimedia Commons | Public domain (NASA work) |
| 04 | Lighting sphere, rendered by `tools/make_sphere.py` | Made for this project |
| 07, 08 | Lighthouse still, generated with FLUX 3 by `07-image-to-video/run.py` | Made for this project |
| 08 | Lighthouse keeper, night end frame and clay first frame, generated with FLUX 3 by `08-editing-modes/run.py` | Made for this project |
