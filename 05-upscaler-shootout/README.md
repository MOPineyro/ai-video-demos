# 05 Upscaler shootout with a known answer

Status: complete.

## What it shows

A sharp 1080p street clip is shrunk to 854x480 with ffmpeg. Four AI upscalers and one plain ffmpeg resize bring it back to 1080p. Because we kept the real 1080p frames, every result can be scored against the right answer with PSNR and SSIM, two standard measures of how close one image is to another. The grid shows all of them together, and the zoom grid shows real pixels (no scaling) on the store signs.

## Model IDs

| Upscaler | Endpoint | Arguments beyond `video_url` |
|---|---|---|
| FlashVSR+ | `openimaginglab/flashvsr-plus` | `upscale_factor: 2.25`, `model: "turbo"`, `preserve_audio: false` |
| SeedVR2 | `fal-ai/seedvr/upscale/video` | `upscale_mode: "target"`, `target_resolution: "1080p"` |
| Topaz Proteus | `topaz/upscale/video/precision` | `model: "Proteus"`, `upscale_factor: 2.25` |
| Topaz Starlight | `topaz/upscale/video/generative` | `model: "Starlight Precise 2.6"`, `upscale_factor: 2.25` |
| Baseline | ffmpeg `scale=1920:1080:flags=bicubic` | runs locally |

All four endpoint IDs were confirmed on fal before the run. No model was substituted. All four ran in parallel on the same uploaded 480p file.

## Runtime and scores

Scores are against the real 1080p frames, 120 frames each. Higher is closer to the original.

| Upscaler | Processing time | PSNR (dB) | SSIM |
|---|---|---|---|
| ffmpeg bicubic (local) | under 1 s | 36.03 | 0.964 |
| Topaz Proteus | 31 s | 32.58 | 0.947 |
| SeedVR2 | 191 s | 29.61 | 0.893 |
| Topaz Starlight Precise 2.6 | 101 s | 27.24 | 0.831 |
| FlashVSR+ (turbo) | 11 s | 26.91 | 0.832 |

The four fal jobs ran in parallel, so the whole run took as long as the slowest one, 191 s. Wall clock was within about 3 s of processing time for every job. Full numbers, including luma-only scores, are in `output/metrics.md` and `output/metrics.json`.

## Why the plain resize wins on the numbers

- The 480p input was made with a clean, high-quality downscale and almost no compression. Simple math can undo most of that, so bicubic gets close.
- PSNR and SSIM reward matching the original pixel for pixel. Generative upscalers invent plausible detail, such as sharp edges and text strokes. Invented detail that's in the wrong place scores worse than blur.
- Real-world footage (compressed, noisy, old) is where AI upscalers help. This test is the best case for bicubic on purpose: it shows what the metrics measure and what they miss.

## What the zoom shows

`output/comparison_zoom_1to1.mp4` crops the Shoppers Drug Mart, Extreme Fitness, AMC IMAX and Yonge St signs at 1:1 pixels.

- Bicubic: soft, but every letter is where it should be.
- Topaz Proteus: the most faithful AI result. Slightly sharper than bicubic, text still correct.
- Topaz Starlight: the sharpest and best looking, but it rewrote "DRUG MART" as "DRUG MARTE".
- SeedVR2: crisp edges, but "DRUG MART" turns into made-up letters.
- FlashVSR+: the fastest, but small text turns into squiggles.

## Files

- `input/ground_truth_1080p.mp4`: 5 s, 1920x1080, 23.976 fps, 120 frames.
- `input/degraded_480p.mp4`: the 854x480 lanczos downscale every upscaler received.
- `output/ffmpeg_bicubic_1080p.mp4`, `output/flashvsr_plus.mp4`, `output/seedvr2.mp4`, `output/topaz_proteus.mp4`, `output/topaz_starlight.mp4`: the results.
- `output/comparison_zoom_1to1.mp4`: the comparison to show. 3x2 grid of 1:1 crops, each labelled with PSNR, SSIM and processing time.
- `output/comparison_grid.mp4`: the same 3x2 grid, full frame scaled down.
- `output/metrics.md`, `output/metrics.json`: the scores.
- `output/run_log.json`: request IDs and timings.

## Re-run

```bash
export FAL_KEY=...
python3 run.py --dry-run        # print the four calls, run nothing
python3 run.py                  # about 3 min (SeedVR2 is the slow one)
python3 run.py --metrics-only   # no fal calls: rescore and rebuild both grids from files on disk
```

Some models return a few pixels more or less than 1920x1080 (FlashVSR+ 1922x1080, SeedVR2 1936x1088, Starlight 1918x1078). `tools/metrics.py` scales each result to exactly 1920x1080 before scoring.

## Source and license

Same source as demo 02: "Diagonal crosswalk at Yonge & Dundas" by Raysonho @ Open Grid Scheduler / Grid Engine, CC0, Wikimedia Commons file `DiagonalCrosswalkYongeDundas.webm`. Cut between 36 s and 41 s at the original 1920x1080.

## Talking point

"The plain ffmpeg resize beat every AI upscaler on PSNR, because the AI models make up detail, and the zoom shows the catch: the prettiest result changed the text on a store sign."
