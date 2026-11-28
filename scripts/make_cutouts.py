"""Sticker cut-outs with a *uniform* white keyline.

The earlier version grew the outline with blur+threshold, so its width drifted wherever the
mask edge was soft (thin at the hair, fat at the shoulders). This version offsets properly:
an exact Euclidean distance transform of the mask gives every outside pixel its distance to
the subject, and the ring is every pixel within R of it - constant width, round corners.
The EDT runs at quarter resolution (cheap) and the ring is upscaled bicubically, which also
anti-aliases it.
"""
from pathlib import Path

import os
import numpy as np
from PIL import Image, ImageFilter
import onnxruntime as ort

P = Path(__file__).resolve().parent.parent
# The 168 MB u2net model is not shipped: download on first use into $ROLLUP_CACHE/models,
# or point at it with ROLLUP_U2NET.
MODEL = Path(os.environ.get("ROLLUP_U2NET")
             or (Path(os.environ.get("ROLLUP_CACHE", Path.home() / ".cache" / "rollup"))
                 / "models" / "u2net.onnx"))
ASSETS = P / "public" / "assets"
WORK_W = 1600
KEYLINE_PX = 20        # ring width in final pixels (uniform, round)

JOBS = {
    "lisa_cook": {"crop": None, "mask_out": []},
    "bill_ackman": {"crop": (0.0, 0.02, 1.0, 1.0), "mask_out": []},
    "arthur_hayes": {"crop": (0.0, 0.00, 1.0, 1.0), "mask_out": []},
    "paul_volcker": {
        "crop": (0.04, 0.02, 1.0, 0.64),
        "mask_out": [(0.84, 0.64, 1.0, 1.0), (0.700, 0.755, 0.790, 1.0)],
    },
}


def edt_1d(f: np.ndarray) -> np.ndarray:
    """Felzenszwalb 1-D squared distance transform."""
    n = f.shape[0]
    d = np.empty(n, dtype=np.float64)
    v = np.zeros(n, dtype=np.int32)
    z = np.empty(n + 1, dtype=np.float64)
    k = 0
    v[0] = 0
    z[0] = -np.inf
    z[1] = np.inf
    for q in range(1, n):
        s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2.0 * q - 2.0 * v[k])
        while s <= z[k]:
            k -= 1
            s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2.0 * q - 2.0 * v[k])
        k += 1
        v[k] = q
        z[k] = s
        z[k + 1] = np.inf
    k = 0
    for q in range(n):
        while z[k + 1] < q:
            k += 1
        d[q] = (q - v[k]) ** 2 + f[v[k]]
    return d


def edt(binary: np.ndarray) -> np.ndarray:
    """Squared Euclidean distance from every pixel to the nearest True pixel."""
    big = 1e12
    f = np.where(binary, 0.0, big)
    rows = np.empty_like(f)
    for y in range(f.shape[0]):
        rows[y] = edt_1d(f[y])
    out = np.empty_like(rows)
    for x in range(rows.shape[1]):
        out[:, x] = edt_1d(rows[:, x])
    return out


def raw_mask(sess, img: Image.Image) -> Image.Image:
    small = img.resize((320, 320), Image.BILINEAR)
    x = np.asarray(small, dtype=np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    x = np.transpose((x - mean) / std, (2, 0, 1))[None].astype(np.float32)
    pred = sess.run(None, {sess.get_inputs()[0].name: x})[0][0, 0]
    pred = (pred - pred.min()) / (pred.max() - pred.min() + 1e-8)
    return Image.fromarray((pred * 255).astype(np.uint8)).resize(img.size, Image.BILINEAR)


def smoothstep(a: np.ndarray, lo: float, hi: float) -> np.ndarray:
    t = np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def build(name: str, sess) -> None:
    src = ASSETS / f"{name}.jpg"
    dst = ASSETS / f"{name}_cut.png"
    opt = JOBS[name]

    im = Image.open(src).convert("RGB")
    if opt["crop"]:
        l, t, r, b = opt["crop"]
        w, h = im.size
        im = im.crop((int(l * w), int(t * h), int(r * w), int(b * h)))
    scale = WORK_W / im.width
    im = im.resize((WORK_W, int(round(im.height * scale))), Image.LANCZOS)

    m = raw_mask(sess, im)
    a = np.asarray(m, dtype=np.float32) / 255.0
    hh, ww = a.shape
    for (x0, y0, x1, y1) in opt["mask_out"]:
        a[int(y0 * hh):int(y1 * hh), int(x0 * ww):int(x1 * ww)] = 0.0

    a = smoothstep(a, 0.34, 0.62)
    mask = Image.fromarray((a * 255).astype(np.uint8), mode="L")
    mask = mask.filter(ImageFilter.MedianFilter(13))
    mask = mask.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9))

    # trim to the subject
    arr = np.asarray(mask, dtype=np.float32) / 255.0
    valid = arr > 0.5
    rows = np.where(valid.mean(axis=1) > 0.004)[0]
    cols = np.where(valid.mean(axis=0) > 0.004)[0]
    pad = 8
    bbox = (max(0, int(cols[0]) - pad), max(0, int(rows[0]) - pad),
            min(mask.width, int(cols[-1]) + 1 + pad), min(mask.height, int(rows[-1]) + 1 + pad))
    im = im.crop(bbox)
    mask = mask.crop(bbox)

    # uniform ring from a quarter-resolution distance transform
    q = 4
    small = mask.resize((max(8, mask.width // q), max(8, mask.height // q)), Image.BILINEAR)
    sb = np.asarray(small) > 127
    dist_small = np.sqrt(edt(sb))             # distance to the subject, in quarter pixels
    r_small = KEYLINE_PX / q
    ring_small = sb | (dist_small <= r_small)
    ring = Image.fromarray((ring_small * 255).astype(np.uint8), mode="L").resize(mask.size, Image.BICUBIC)
    ring = ring.filter(ImageFilter.GaussianBlur(0.8))   # soft anti-aliased edge

    subject = im.convert("L").convert("RGB")
    subj = subject.convert("RGBA")
    subj.putalpha(mask)

    out = Image.new("RGBA", im.size, (255, 255, 255, 0))
    out.putalpha(ring)
    out.alpha_composite(subj)
    out.save(dst, optimize=True)
    print(f"{name}: {out.size[0]}x{out.size[1]}  ring {KEYLINE_PX}px  {dst.stat().st_size // 1024} KB")


if __name__ == "__main__":
    sess = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
    for n in JOBS:
        build(n, sess)
