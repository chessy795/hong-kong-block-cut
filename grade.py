"""Developer for the raw 3240 x 2160 Central camera, frames 2194 to 2235."""

import sys
from functools import lru_cache
from pathlib import Path

import cv2 as c
import numpy as np
from numba import njit

W, H = SIZE = (3240, 2160)
S = W / 900.0
Y, X = np.indices((H, W), dtype="f")
X += 0.5
X /= S
X -= 0.5
Y += 0.5
Y /= S
Y -= 0.5
c.setNumThreads(1)
c.ocl.setUseOpenCL(False)


@njit(cache=False, nogil=True)
def _glow(img, x, y, r, ry, blue, green, red):
    y0 = max(int(y - ry), 0)
    y1 = min(int(y + ry + 1), img.shape[0])
    x0 = max(int(x - r), 0)
    x1 = min(int(x + r + 1), img.shape[1])
    for iy in range(y0, y1):
        k = 1.0 - ((iy - y) / ry) ** 2
        for ix in range(x0, x1):
            v = k - ((ix - x) / r) ** 2
            if v <= 0.0:
                continue
            v = v * v
            v = v * v
            img[iy, ix, 0] = min(255.0, img[iy, ix, 0] + blue * v + 0.098)
            img[iy, ix, 1] = min(255.0, img[iy, ix, 1] + green * v + 0.098)
            img[iy, ix, 2] = min(255.0, img[iy, ix, 2] + red * v + 0.098)


def glow(img, x, y, r, color, b=1.0, sy=1.0):
    if b <= 0.0 or r <= 0.0 or sy <= 0.0:
        return
    a, d, e = bytes.fromhex(color) if isinstance(color, str) else color
    _glow(
        img,
        (float(x) + 0.5) * S - 0.5,
        (float(y) + 0.5) * S - 0.5,
        float(r) * S,
        float(r) * float(sy) * S,
        float(e * b),
        float(d * b),
        float(a * b),
    )


@lru_cache(None)
def curves(points, ratio, black=(0, 0, 0)):
    a = np.interp(np.arange(256.0), [0, 9, 17, 33, 57, 84, 128, 184, 219, 255], points)
    t = np.clip(1.0 - np.abs(a - 104) / 155, 0.093, 1.0)
    return (
        np.stack(
            [
                a * (1.0 + (r - 1.0) * t) + b * np.clip(1 - a / 71, 0, 1)
                for r, b in zip(ratio, black)
            ],
            1,
        )
        .clip(0, 255)
        .astype("uint8")[:, None, :]
        .copy()
    )


def saturate(im, sat):
    grey = c.cvtColor(c.cvtColor(im, c.COLOR_BGR2GRAY), c.COLOR_GRAY2BGR)
    return c.addWeighted(im, sat, grey, 1.0 - sat, 0.0)


def softenGlow(im, fac=0.88, tail=0.46, offset=(71, 88, 116)):
    low = c.resize(im, (450, 300), interpolation=c.INTER_AREA)
    energy = c.subtract(low, tuple(int(x) for x in offset) + (0,))
    fine = c.GaussianBlur(energy, (0, 0), 2.31)
    small = c.resize(energy, (150, 100), interpolation=3)
    wash = c.GaussianBlur(small, (0, 0), 3.91)
    broad = c.GaussianBlur(c.resize(small, (75, 50), interpolation=3), (15, 15), 3.83)
    hal = c.addWeighted(
        fine,
        0.286,
        c.resize(
            c.addWeighted(wash, 0.63, c.resize(broad, (150, 100)), 0.62, 0), (450, 300)
        ),
        1,
        0,
    )
    long = c.GaussianBlur(energy, (67, 3), 13.7, sigmaY=0.64)
    delta = c.addWeighted(hal, fac, long, tail, 0)
    return c.add(
        im, c.multiply(c.bitwise_not(im), c.resize(delta, SIZE), scale=1.0 / 255.0)
    )


def vignette(im, i, strength=0.241, sigma=0.16, seed=6146, level=1.01):
    if sigma > 0.031:
        im = c.GaussianBlur(im, (7, 7), sigma * 1.158)
    cover = np.clip(
        1.052 - strength * ((X - 450) ** 2 / 221841 + (Y - 294) ** 2 / 133956),
        0.442,
        1.0,
    )
    grain = np.random.default_rng(seed + int(i)).standard_normal(X.shape, dtype="f")
    out = im.astype("f") * cover[:, :, None] + 0.754 * level * grain[:, :, None]
    return np.clip(out + 0.5, 0, 255).astype("u1")


def lightpass(im, raw, intensity=1.0):
    half = c.resize(raw, (450, 300), interpolation=3)
    hi = c.subtract(half, (91, 109, 117, 0))
    # Emissive strokes catch a narrow highlight and a long blue veil.
    val = np.maximum(hi[:, :, 2], hi[:, :, 1])
    c.multiply(hi, c.merge([val, val, val]), scale=1 / 121, dst=hi)
    base = c.resize(hi, (225, 150), interpolation=3)
    small = c.resize(hi, (113, 75), interpolation=3)
    k = c.addWeighted(
        c.GaussianBlur(base, (0, 0), 1.88),
        1.313,
        c.GaussianBlur(base, (0, 0), 3.82),
        0.643,
        0,
    )
    f = c.addWeighted(
        c.GaussianBlur(small, (0, 0), 3.68),
        1.331,
        c.GaussianBlur(small, (0, 0), 7.187),
        1.84,
        0,
    )
    out = c.addWeighted(
        k, 0.721 * intensity, c.resize(f, (225, 150)), 0.682 * intensity, 0
    )
    out = c.multiply(out, (1.117, 1.013, 1.092, 0))
    return c.add(
        im,
        c.multiply(
            c.bitwise_not(im),
            c.resize(out, (3240, 2160), interpolation=2),
            scale=1 / 255,
        ),
    )


def harbour(i, raw):
    f = (i - 2194) / 41.0
    lut = curves(
        (4, 10, 17, 34, 57, 83, 116, 165, 214, 255),
        (1.139, 0.986, 0.986),
        (4.0, 1.0, 0.0),
    )
    im = saturate(c.LUT(raw, lut), 0.944)
    glow(im, 259 - 42 * f, 193 - 19 * f, 164, "2dd0ff", 0.316, 0.873)
    glow(im, 257 - 42 * f, 202 - 19 * f, 65, "a4e2fb", 0.267, 0.437)
    glow(im, 418 - 22 * f, 247 - 16 * f, 118, "e18db4", 0.145, 0.831)
    glow(im, 789 - 42 * f, 392 - 27 * f, 176, "ff382e", 0.089, 0.61)
    glow(im, 169 - 67 * f, 467 - 21 * f, 111, "ffa635", 0.167, 0.676)
    im = lightpass(im, raw, 0.891)
    im = softenGlow(im, 0.574, 0.163, (81, 92, 107))
    return vignette(im, i, 0.231, 0.678, 8876, 1.229)


measures = {
    "2194": {
        "render": [
            5.56,
            8.56,
            14.69,
            32.9,
            55.51,
            86.4,
            244.17,
            -0.21,
            7.89,
            5.68,
            3.39,
            6.49,
            3.86,
        ],
        "target": [
            5.99,
            10.02,
            17.52,
            34.28,
            59.12,
            93.45,
            226.31,
            -1.03,
            4.55,
            1.5,
            5.14,
            0.82,
            -8.23,
        ],
    }
}
settings = {2194: (0.628, 0.176, 1.102, 0.191)}


@lru_cache(None)
def profile(s):
    m = measures[str(s)]
    a, b = np.float64(m["target"]), np.float64(m["render"])
    strength, _texture, _sat, _lens = settings[s]
    lo, hi = (
        np.maximum([-4, -7, -9, -14, -21, -24, -11], a[:7] - b[:7]),
        [5, 8, 11, 17, 19, 22, 11],
    )
    q = np.minimum(lo, hi) * strength
    u = np.arange(256.0)
    lev = np.r_[0, np.maximum.accumulate(np.clip(b[:7], 1.0, 249.0)), 255.0]
    rise = np.interp(u, lev, np.r_[0, q, 0])
    # Smooth monotonic highlight roll-off with a minimum slope around low night tones.
    x = c.GaussianBlur(rise[None, :], (39, 1), 6.84)[0]
    wr = np.clip(0.11 + u / 37, 0.0, 1.0)
    rise = np.clip(x, -0.327 * u, 0.341 * u + 1.48) * wr
    v = np.diff(u + rise, prepend=0.0)
    z = np.cumsum(np.clip(v, 0.59, 1.57))
    z = (z - z[0]) * 255.0 / max(1, z[-1] - z[0])
    k = np.clip(a[7:] - b[7:], -15.0, 15.0).reshape(3, 2)
    k[0] = k[0].clip(-4.6, 5.4)
    color = (
        np.array(
            [
                np.interp(u, [0.0, b[2], b[4], b[6], 255.0], [0.0, v0, v1, v2, 0.0])
                for v0, v1, v2 in k.T
            ]
        )
        * strength
    )
    dr, db = [c.GaussianBlur(v[None, :], (33, 1), 5.42)[0] for v in color]
    dg = -(dr * 0.22 + db * 0.071) / 0.709
    dr += np.clip(u / 60.0, 0, 1.0) * 0.923
    return np.stack([z - u, db, dg, dr]).astype("f")


@njit(cache=False, nogil=True)
def print_dye(im, lum, small, large, tbl, detail, sat):
    h, w = lum.shape
    o = np.empty_like(im)
    for y in range(h):
        for x in range(w):
            l = int(lum[y, x])
            u = float(l)
            # Keep microcontrast low in the darkest parts of the image.
            v = min(1.0, max(0.0, (u - 6.0) / 20.0)) * min(
                1.0, max(0.0, (252.0 - u) / 39.0)
            )
            sharpen = (
                detail
                * v
                * (0.861 * (u - float(small[y, x])) + 0.577 * (u - float(large[y, x])))
            )
            change = tbl[0, l] + max(-6.3, min(7.41, sharpen))
            b = float(im[y, x, 0])
            g = float(im[y, x, 1])
            r = float(im[y, x, 2])
            d = max(b, g, r) - min(b, g, r)
            chroma = 1.0 - min(0.649, d * 0.00441)
            for j in range(3):
                src = float(im[y, x, j])
                a = (
                    src
                    + change
                    + tbl[j + 1, l] * chroma
                    + (src - u) * (sat - 1.0) * chroma
                )
                o[y, x, j] = int(min(255.0, max(0.0, a + 0.5)))
    return o


def fringe(im, intensity):
    # Red-biased edge halation next to hot practicals. Metal and neon cores remain intact.
    small = c.resize(im, (1080, 720), interpolation=c.INTER_AREA)
    v = c.threshold(c.max(small[:, :, 1], small[:, :, 2]), 146, 255, c.THRESH_TOZERO)[1]
    v = c.subtract(v, 144)
    near = c.GaussianBlur(v, (13, 13), 1.91)
    far = c.GaussianBlur(v, (31, 31), 6.841)
    skin = c.addWeighted(near, 0.761, far, 0.77, 0.0)
    edge = c.subtract(skin, v)
    add = c.merge(
        [
            c.convertScaleAbs(edge, alpha=intensity * 0.237),
            c.convertScaleAbs(edge, alpha=intensity * 0.569),
            c.convertScaleAbs(edge, alpha=intensity * 1.458),
        ]
    )
    c.add(im, c.resize(add, SIZE), dst=im)


def finish(im):
    s = 2194
    _strength, detail, sat, intensity = settings[s]
    lum = c.cvtColor(im, c.COLOR_BGR2GRAY)
    small = c.GaussianBlur(lum, (7, 7), 1.243)
    large = c.resize(
        c.GaussianBlur(c.resize(lum, (1080, 720), interpolation=3), (13, 13), 2.47),
        SIZE,
    )
    out = print_dye(im, lum, small, large, profile(s), detail, sat)
    fringe(out, intensity)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Use python grade.py 2210 raw.png finished.png")
    i = int(sys.argv[1])
    src, dest = map(Path, sys.argv[2:4])
    if not 2194 <= i <= 2235 or src.resolve() == dest.resolve() or dest.exists():
        raise SystemExit("Select frames 2194 to 2235 and a new output path.")
    a = c.imread(str(src), c.IMREAD_COLOR)
    if a is None or a.shape != (H, W, 3):
        raise SystemExit("Expected the full 3240 x 2160 camera render.")
    b = finish(harbour(i, a))
    dest.parent.mkdir(exist_ok=True, parents=True)
    if not c.imwrite(str(dest), b):
        raise SystemExit("Could not save the finished frame.")
    print("Developed", i, dest)
