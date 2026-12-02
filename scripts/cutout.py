"""Portrait cut-out in the skill's order: resize to final height -> segment (ISNet) -> 8 px white keyline in
final pixels -> desaturate last. Base dissolved so the cut edge never reads as a pasted rectangle."""
import sys, numpy as np, onnxruntime as ort
from PIL import Image, ImageFilter
src, out, H, model = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
crop = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else None
im = Image.open(src).convert('RGB')
if crop:  # fractional crop l,t,r,b
    W0, H0 = im.size; im = im.crop((int(crop[0]*W0), int(crop[1]*H0), int(crop[2]*W0), int(crop[3]*H0)))
w = round(im.width * H / im.height); im = im.resize((w, H), Image.LANCZOS)
sess = ort.InferenceSession(model, providers=['CPUExecutionProvider'])
if 'u2net' in model:
    x = np.asarray(im.resize((320, 320), Image.LANCZOS), dtype=np.float32) / 255.0
    x = (x - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)
else:
    x = np.asarray(im.resize((1024, 1024), Image.LANCZOS), dtype=np.float32) / 255.0
    x = (x - 0.5) / 1.0
x = x.transpose(2, 0, 1)[None].astype(np.float32)
pred = sess.run(None, {sess.get_inputs()[0].name: x})[0][0, 0]
pred = (pred - pred.min()) / (pred.max() - pred.min() + 1e-8)
mask = Image.fromarray((pred * 255).astype(np.uint8)).resize((w, H), Image.LANCZOS)
m = np.asarray(mask, dtype=np.float32) / 255
m = np.clip((m - 0.15) / 0.7, 0, 1)
# pad so the keyline has room
P = 14
rgb = np.zeros((H + P * 2, w + P * 2, 3), np.float32); rgb[P:P+H, P:P+w] = np.asarray(im, np.float32)
a = np.zeros((H + P * 2, w + P * 2), np.float32); a[P:P+H, P:P+w] = m
# keyline: dilate alpha by 8 px (final pixels)
hard = Image.fromarray(((a > 0.5) * 255).astype(np.uint8))
dil = np.asarray(hard.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
# desaturate last (luma) with a little contrast
g = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
g = np.clip((g - 128) * 1.12 + 128, 0, 255)
col = np.where(a[..., None] > 0, np.repeat(g[..., None], 3, 2), 255.0)
col = col * a[..., None] + 255.0 * (1 - a[..., None])     # outside the subject: white keyline colour
alpha = np.maximum(a, dil)
# dissolve the base (bottom 22%)
Ht = H + 2 * P
fade = np.clip((np.arange(Ht) - (Ht * 0.88)) / (Ht * 0.11), 0, 1)
alpha = alpha * (1 - fade[:, None])
# soften the sides where the shoulders run off the source frame (no hard vertical cut)
Wt = w + 2 * P
side = np.clip(np.minimum(np.arange(Wt), Wt - 1 - np.arange(Wt)) / (Wt * 0.10), 0, 1)
rows = np.clip((np.arange(Ht) - Ht * 0.45) / (Ht * 0.15), 0, 1)
alpha = alpha * (1 - rows[:, None] * (1 - side[None, :]))
outim = np.dstack([col, alpha * 255]).astype(np.uint8)
Image.fromarray(outim, 'RGBA').save(out)
print(out, outim.shape)
