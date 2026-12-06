import argparse
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CLASSES = ["crazing", "inclusion", "patches", "pitted_surface", "rolled-in_scale", "scratches"]


def smooth_noise(size, scale, rng):
    n = max(2, size // scale)
    small = rng.random((n, n)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


def steel_background(size, rng):
    base = rng.uniform(0.45, 0.65)
    grain = rng.normal(0, 1, (size, max(2, size // 16))).astype(np.float32)
    grain = np.asarray(Image.fromarray(((grain - grain.min()) / (np.ptp(grain) + 1e-6) * 255).astype(np.uint8))
                       .resize((size, size), Image.BILINEAR), dtype=np.float32) / 255.0
    light = smooth_noise(size, size // 2, rng)
    fine = rng.normal(0, 1, (size, size)).astype(np.float32)
    bg = base + 0.08 * (grain - 0.5) + 0.10 * (light - 0.5) + 0.03 * fine
    return np.clip(bg, 0, 1)


def to_layer(size):
    layer = Image.new("L", (size, size), 0)
    return layer, ImageDraw.Draw(layer)


def apply_layer(bg, layer, strength, blur=0.0):
    if blur > 0:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    m = np.asarray(layer, dtype=np.float32) / 255.0
    return np.clip(bg + strength * m, 0, 1)


def crazing(bg, size, rng):
    layer, d = to_layer(size)
    for _ in range(rng.integers(25, 60)):
        x, y = rng.uniform(0, size, 2)
        ang = rng.uniform(-0.6, 0.6) + (math.pi / 2 if rng.random() < 0.3 else 0)
        for _ in range(rng.integers(2, 5)):
            L = rng.uniform(size * 0.03, size * 0.10)
            nx, ny = x + L * math.cos(ang), y + L * math.sin(ang)
            d.line([(x, y), (nx, ny)], fill=int(rng.uniform(120, 255)), width=1)
            x, y, ang = nx, ny, ang + rng.uniform(-0.9, 0.9)
    return apply_layer(bg, layer, -rng.uniform(0.15, 0.30), blur=0.6)


def inclusion(bg, size, rng):
    layer, d = to_layer(size)
    for _ in range(rng.integers(3, 10)):
        cx, cy = rng.uniform(0, size, 2)
        w, h = rng.uniform(size * 0.05, size * 0.25), rng.uniform(size * 0.015, size * 0.05)
        d.ellipse([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], fill=int(rng.uniform(150, 255)))
    return apply_layer(bg, layer, -rng.uniform(0.25, 0.45), blur=1.2)


def patches(bg, size, rng):
    blob = smooth_noise(size, int(size / rng.uniform(4, 8)), rng)
    thr = rng.uniform(0.55, 0.7)
    mask = np.clip((blob - thr) / (1 - thr), 0, 1)
    mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)),
                      dtype=np.float32) / 255.0
    return np.clip(bg - rng.uniform(0.25, 0.45) * mask, 0, 1)


def pitted_surface(bg, size, rng):
    layer, d = to_layer(size)
    n_clusters = rng.integers(1, 4)
    for _ in range(n_clusters):
        cx, cy = rng.uniform(0, size, 2)
        spread = rng.uniform(size * 0.1, size * 0.35)
        for _ in range(rng.integers(15, 45)):
            x, y = rng.normal(cx, spread), rng.normal(cy, spread)
            r = rng.uniform(size * 0.006, size * 0.025)
            d.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(150, 255)))
    return apply_layer(bg, layer, -rng.uniform(0.25, 0.45), blur=0.7)


def rolled_in_scale(bg, size, rng):
    layer, d = to_layer(size)
    for _ in range(rng.integers(12, 35)):
        cx, cy = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(size * 0.02, size * 0.06)
        k = rng.integers(4, 8)
        pts = []
        for i in range(k):
            a = 2 * math.pi * i / k + rng.uniform(-0.4, 0.4)
            rr = r * rng.uniform(0.5, 1.3)
            pts.append((cx + 1.8 * rr * math.cos(a), cy + 0.7 * rr * math.sin(a)))
        d.polygon(pts, fill=int(rng.uniform(120, 255)))
    out = apply_layer(bg, layer, -rng.uniform(0.18, 0.35), blur=0.8)
    return np.clip(out + 0.04 * rng.normal(0, 1, out.shape), 0, 1)


def scratches(bg, size, rng):
    layer, d = to_layer(size)
    base_ang = rng.uniform(0, math.pi)
    for _ in range(rng.integers(1, 5)):
        ang = base_ang + rng.uniform(-0.25, 0.25)
        cx, cy = rng.uniform(0, size, 2)
        L = rng.uniform(size * 0.5, size * 1.2)
        pts = []
        for t in np.linspace(-L / 2, L / 2, 8):
            pts.append((cx + t * math.cos(ang) + rng.normal(0, 0.8), cy + t * math.sin(ang) + rng.normal(0, 0.8)))
        d.line(pts, fill=int(rng.uniform(170, 255)), width=int(rng.integers(1, 3)))
    sign = 1 if rng.random() < 0.5 else -1
    return apply_layer(bg, layer, sign * rng.uniform(0.2, 0.4), blur=0.5)


GENERATORS = {
    "crazing": crazing,
    "inclusion": inclusion,
    "patches": patches,
    "pitted_surface": pitted_surface,
    "rolled-in_scale": rolled_in_scale,
    "scratches": scratches,
}


def nuisances(arr, rng):
    img = Image.fromarray((arr * 255).astype(np.uint8))
    if rng.random() < 0.5:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    if rng.random() < 0.5:
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
    if rng.random() < 0.3:
        img = img.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 1.0)))
    a = np.asarray(img, dtype=np.float32) / 255.0
    a = (a - a.mean()) * rng.uniform(0.7, 1.3) + a.mean() + rng.uniform(-0.1, 0.1)
    a = a + rng.normal(0, rng.uniform(0.01, 0.04), a.shape)
    return np.clip(a, 0, 1)


def make_image(cls, size, rng):
    bg = steel_background(size, rng)
    return nuisances(GENERATORS[cls](bg, size, rng), rng)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="data/steel_defects")
    p.add_argument("--per-class", type=int, default=300)
    p.add_argument("--size", type=int, default=128)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()

    rng = np.random.default_rng(a.seed)
    random.seed(a.seed)
    for cls in CLASSES:
        folder = os.path.join(a.out, cls)
        os.makedirs(folder, exist_ok=True)
        for i in range(a.per_class):
            arr = make_image(cls, a.size, rng)
            Image.fromarray((arr * 255).astype(np.uint8)).save(os.path.join(folder, f"{cls}_{i:04d}.png"))
        print(f"{cls:16s} -> {a.per_class} images in {folder}")
    print(f"Done: {a.per_class * len(CLASSES)} images of {a.size}x{a.size} (grayscale).")


if __name__ == "__main__":
    main()
