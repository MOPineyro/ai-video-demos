#!/usr/bin/env python3
"""Demo 00: toy diffusion. A small picture turns into noise, then noise turns back into it.

  python3 toy_diffusion.py    # a second or two on a laptop CPU, numpy and Pillow only

The denoiser is trained here on a single picture, so it memorizes that picture.
That's enough to show the loop, but it can't invent new images.
"""
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "output"
SIZE = 64    # the picture is 64x64 pixels
T = 100      # number of noise steps
SCALE = 4    # saved frames are enlarged 4x so the pixels are easy to see
SEED = 0

# Noise schedule. BETAS[t] is how much noise step t adds, and it grows in a straight
# line. The top value is 0.1 so that 100 steps end at almost pure noise. Index 0 is
# the clean picture, so it adds nothing.
BETAS = np.concatenate([[0.0], np.linspace(1e-4, 0.1, T)])
ALPHAS = 1.0 - BETAS
ALPHA_BAR = np.cumprod(ALPHAS)   # how much of the picture is left at step t (1 = all of it)

try:
    FONT = ImageFont.load_default(size=16)   # caption font, Pillow 10.1 or newer
except TypeError:
    FONT = ImageFont.load_default()          # older Pillow only has a small one


def make_image():
    """Draw the test picture: a sun, a triangle, a strip of ground and the letters AI."""
    img = Image.new("RGB", (SIZE, SIZE), (18, 24, 66))
    d = ImageDraw.Draw(img)
    d.ellipse((5, 4, 25, 24), fill=(255, 205, 40))
    d.polygon([(34, 25), (60, 25), (47, 4)], fill=(230, 70, 80))
    d.rectangle((0, 55, SIZE, SIZE), fill=(40, 170, 150))
    letter_a = [((13, 50), (21, 31), (29, 50)), ((17, 44), (25, 44))]
    letter_i = [((45, 31), (45, 50)), ((39, 31), (51, 31)), ((39, 50), (51, 50))]
    for stroke in letter_a + letter_i:
        d.line(stroke, fill=(245, 245, 245), width=3)
    return np.asarray(img, dtype=np.float64) / 127.5 - 1.0   # pixel values in -1..1


def forward_noise(x0, t, eps):
    """Forward process: jump straight to step t by mixing the picture with noise."""
    return np.sqrt(ALPHA_BAR[t]) * x0 + np.sqrt(1.0 - ALPHA_BAR[t]) * eps


def train_denoiser(x0, rng, copies=16):
    """Train the denoiser: for every step and every pixel, a straight line that guesses the noise.

    For each step t we make noisy copies of the picture. We added the noise ourselves,
    so we know the right answer, and we fit noise_guess = slope * noisy_pixel + offset
    with least squares. With one picture the fit is exact: take the noise out of any
    noisy copy and the same picture is left. So the denoiser ends up storing the picture.
    """
    slope, offset = np.zeros((T + 1, *x0.shape)), np.zeros((T + 1, *x0.shape))
    for t in range(1, T + 1):
        eps = rng.standard_normal((copies, *x0.shape))
        x_t = forward_noise(x0, t, eps)
        dx, de = x_t - x_t.mean(axis=0), eps - eps.mean(axis=0)
        slope[t] = (dx * de).sum(axis=0) / (dx * dx).sum(axis=0)
        offset[t] = eps.mean(axis=0) - slope[t] * x_t.mean(axis=0)
    return slope, offset


def predict_noise(model, x_t, t):
    """Ask the trained denoiser how much of x_t is noise."""
    slope, offset = model
    return slope[t] * x_t + offset[t]


def reverse_denoise(model, shape, rng):
    """Reverse process: start from pure noise and walk back from t=T to t=0."""
    x = rng.standard_normal(shape)
    frames = [x]
    for t in range(T, 0, -1):
        eps_guess = predict_noise(model, x, t)
        # DDPM update: take out this step's share of the guessed noise.
        x = (x - BETAS[t] / np.sqrt(1.0 - ALPHA_BAR[t]) * eps_guess) / np.sqrt(ALPHAS[t])
        if t > 1:   # then add a little fresh noise back, except on the last step
            x = x + np.sqrt(BETAS[t]) * rng.standard_normal(shape)
        frames.append(x)
    return frames[::-1]   # flipped, so frames[t] is the picture at step t


def to_frame(x, label):
    """Turn an array into an enlarged image with a caption under it."""
    pixels = ((np.clip(x, -1, 1) + 1.0) * 127.5).astype(np.uint8)
    big = Image.fromarray(pixels).resize((SIZE * SCALE, SIZE * SCALE), Image.NEAREST)
    frame = Image.new("RGB", (big.width, big.height + 26), "white")
    frame.paste(big, (0, 0))
    ImageDraw.Draw(frame).text((4, big.height + 3), label, fill="black", font=FONT)
    return frame


def save_outputs(forward, reverse):
    """Save the GIF (forward, then reverse) and a strip of six reverse steps."""
    OUT.mkdir(exist_ok=True)
    steps = range(0, T + 1, 4)   # every 4th step, so the GIF has a few dozen frames
    gif = [to_frame(forward[t], f"forward: add noise, t={t}") for t in steps]
    gif += [to_frame(reverse[t], f"reverse: remove noise, t={t}") for t in reversed(steps)]
    hold = [80] * len(gif)   # milliseconds per frame
    hold[0], hold[len(steps) - 1], hold[-1] = 1200, 800, 2500   # pause on start, noise, result
    gif[0].save(OUT / "noise_to_image.gif", save_all=True, append_images=gif[1:],
                duration=hold, loop=0)

    tiles = [to_frame(reverse[t], f"t={t}") for t in range(T, -1, -(T // 5))]
    w, h = tiles[0].size
    strip = Image.new("RGB", (6 + len(tiles) * (w + 6), h + 12), "white")   # 6 px gaps
    for i, tile in enumerate(tiles):
        strip.paste(tile, (6 + i * (w + 6), 6))
    strip.save(OUT / "strip.png")
    return len(gif)


def main():
    start = time.perf_counter()
    rng = np.random.default_rng(SEED)
    print(f"Toy diffusion: {SIZE}x{SIZE} picture, {T} noise steps, numpy on the CPU")
    x0 = make_image()
    print("1. Drew the test picture.")

    # The same noise sample goes into every frame, so the GIF dissolves instead of flickering.
    eps = rng.standard_normal(x0.shape)
    forward = [forward_noise(x0, t, eps) for t in range(T + 1)]
    print(f"2. Forward: added noise in {T} steps. At t={T} the mix is "
          f"{ALPHA_BAR[T]:.1%} picture and {1 - ALPHA_BAR[T]:.1%} noise.")

    t0 = time.perf_counter()
    model = train_denoiser(x0, rng)
    train_s = time.perf_counter() - t0
    print(f"3. Trained the denoiser in {train_s:.2f} s: a straight line per pixel per step.")
    print("   It saw one picture, so it memorized it. It can redraw this picture and")
    print("   nothing else. A real model learns from many.")

    reverse = reverse_denoise(model, x0.shape, rng)
    print(f"4. Reverse: started from pure noise and denoised in {T} steps. "
          f"Pixel error vs the original: {np.abs(reverse[0] - x0).mean():.4f}.")
    n = save_outputs(forward, reverse)
    print(f"5. Saved noise_to_image.gif ({n} frames) and strip.png in {OUT.parent.name}/output/.")
    print(f"Total time: {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()
