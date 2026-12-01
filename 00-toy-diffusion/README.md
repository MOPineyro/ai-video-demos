[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MOPineyro/ai-video-demos/blob/main/00-toy-diffusion/toy_diffusion.ipynb)

# 00 Toy diffusion

A 64x64 picture dissolves into noise over 100 steps, then comes back out of pure noise in another 100. The script draws the picture itself, trains a tiny denoiser on it and saves `output/noise_to_image.gif` (forward, then reverse) and `output/strip.png` (six reverse steps, t=100 down to t=0). It takes a second or two on a laptop CPU with numpy and Pillow. It needs no API key and downloads nothing.

## Run

The easiest way to try it is the notebook. Click the badge above to open `toy_diffusion.ipynb` in Colab, then pick Runtime > Run all. To run the script yourself:

```bash
python3 00-toy-diffusion/toy_diffusion.py   # from the repo root
python3 toy_diffusion.py                    # or from inside this folder
```

## What's real

- The forward step is the DDPM closed form, `x_t = sqrt(alpha_bar_t) * x0 + sqrt(1 - alpha_bar_t) * eps`, with a linear beta schedule. `alpha_bar_t` is how much of the picture is left at step t.
- Training adds noise to the picture, then fits a model to guess the noise it added. Generation is the DDPM loop: start from pure noise, subtract the predicted noise, and repeat.

## What's simplified

- The denoiser trains on one picture, so it memorizes that picture and can't draw anything else. A real model trains on a huge set of images or clips, and that's what lets it make new ones.
- The denoiser is a straight line per pixel per step, fitted with least squares in about 0.1 s. A real one is a large neural network trained with gradient descent on the same guess-the-noise error.
- There's no prompt and no compression step, and the output is one still picture, not video.

## How it maps to video models

Video models run this same loop on compressed latents instead of pixels. An autoencoder shrinks the frames first. The denoiser is a large neural network, and a text prompt steers every step. Keeping faces, lighting and motion stable across frames is the hard part, and this toy doesn't show it.
