"""Render a lighting-reference sphere for minimax/h3-max/relight.

The relight model reads target lighting from a "sphere render". This draws a
diffuse grey sphere on black, lit by a warm orange key light from the left
and a cool blue rim light from behind-right, plus a little ambient fill.

Usage: python3 tools/make_sphere.py OUT.png [SIZE]
"""
import sys

import numpy as np
from PIL import Image


def norm(v):
    v = np.asarray(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def render(size=1024):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    r = size * 0.42
    cx = cy = size / 2
    x = (xx - cx) / r
    y = -(yy - cy) / r  # +y is up
    d2 = x * x + y * y
    inside = d2 <= 1.0
    z = np.sqrt(np.clip(1.0 - d2, 0.0, 1.0))
    n = np.stack([x, y, z], axis=-1)

    lights = [
        # direction (x right, y up, z toward camera), RGB colour, intensity
        (norm([-0.85, 0.35, 0.55]), np.array([1.00, 0.45, 0.10]), 1.30),  # warm key, left
        (norm([0.95, 0.15, -0.35]), np.array([0.15, 0.35, 1.00]), 1.30),  # cool rim, right/back
        (norm([0.0, -1.0, 0.3]), np.array([0.35, 0.20, 0.45]), 0.10),     # faint purple bounce from below
    ]
    albedo = 0.8
    rgb = np.full(n.shape, 0.01)  # ambient
    for direction, colour, k in lights:
        lam = np.clip((n * direction).sum(-1), 0.0, None)
        rgb += albedo * k * lam[..., None] * colour
    rgb = np.clip(rgb ** (1 / 2.2), 0, 1)
    img = np.zeros((size, size, 3))
    img[inside] = rgb[inside]
    return Image.fromarray((img * 255).astype(np.uint8))


if __name__ == "__main__":
    out = sys.argv[1]
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
    render(size).save(out)
    print(out)
