"""Erstellt aus einem illustrierten Bild ein Suchbild-Paar.

tools/bilder.json:
  [{"id": "alp1", "name": "...", "url": "<Bild>", "ages": [...],
    "diffs": [{"box": [x0, y0, x1, y1], "select": {...}, "change": {...}, "text": "...", "op": "color"}]}]

select: welche Pixel in der Box betroffen sind
  {"hue": [von, bis]}       Farbton in Grad (über 360 hinweg erlaubt, z. B. [340, 15])
  {"minSat": 0.3, "minVal": 0.2, "maxSat": 1, "maxVal": 1}
change: {"hue": neuer Farbton in Grad} oder {"shift": Grad}, optional "sat", "valMul"
Ergebnis: www/levels/<id>_a.jpg, <id>_b.jpg und www/levels/levels.json (Trefferflächen aus den tatsächlich geänderten Pixeln).
"""
import json, os
import numpy as np
from PIL import Image

OUT = 'www/levels'
os.makedirs(OUT, exist_ok=True)
cfg = json.load(open('tools/bilder.json'))


def rgb_to_hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1); mn = a.min(-1); d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rm = m & (mx == r); gm = m & (mx == g) & ~rm; bm = m & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    h = h * 60
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def hsv_to_rgb(h, s, v):
    h = (h % 360) / 60
    i = np.floor(h).astype(int) % 6
    f = h - np.floor(h)
    p = v * (1 - s); q = v * (1 - s * f); t = v * (1 - s * (1 - f))
    out = np.zeros(h.shape + (3,))
    for k, (r, g, b) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        m = i == k
        out[m, 0] = r[m]; out[m, 1] = g[m]; out[m, 2] = b[m]
    return out


def in_hue(h, lo, hi):
    return (h >= lo) & (h <= hi) if lo <= hi else (h >= lo) | (h <= hi)


levels = []
for lv in cfg:
    img = Image.open(lv['file']).convert('RGB')
    W, H = img.size
    a = np.asarray(img).astype(np.float64) / 255
    b = a.copy()
    diffs = []
    for d in lv['diffs']:
        x0, y0, x1, y1 = [int(v) for v in d['box']]
        reg = b[y0:y1, x0:x1]
        h, s, v = rgb_to_hsv(reg)
        sel = d.get('select', {})
        m = np.ones(h.shape, bool)
        if 'hue' in sel: m &= in_hue(h, *sel['hue'])
        if 'notHue' in sel: m &= ~(in_hue(h, *sel['notHue']) & (s > 0.15))
        m &= (s >= sel.get('minSat', 0)) & (s <= sel.get('maxSat', 1))
        m &= (v >= sel.get('minVal', 0)) & (v <= sel.get('maxVal', 1))
        ch = d['change']
        if m.sum() < d.get('minPx', 120):
            print(f'⚠ {lv["id"]}: Unterschied «{d["text"]}» betrifft nur {int(m.sum())} Pixel, nicht eingebaut'); continue
        if ch.get('erase'):
            # Objekt entfernen: Maske etwas ausweiten, Zeile für Zeile mit dem Median der übrigen Pixel füllen
            from PIL import ImageFilter
            mm = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(ch.get('grow', 5)))) > 0
            if 'refHue' in ch and ch.get('protect', True):  # Kanten anderer Objekte (Dach, Blätter) schützen
                mm &= ~((s > 0.25) & ~in_hue(h, *ch['refHue'])) & (v > 0.5)
            ok = ~mm
            if 'refHue' in ch: ok &= in_hue(h, *ch['refHue']) & (s > 0.15)
            if ch.get('fill') == 'rows':  # Zeilenweise mit Median passender Nachbarpixel (gut bei gleichmässigem Himmel)
                src = reg.copy()
                for yy in range(reg.shape[0]):
                    if not mm[yy].any(): continue
                    k = 0
                    while True:
                        lo, hi = max(0, yy - k), min(reg.shape[0], yy + k + 1)
                        keep = ok[lo:hi]
                        if keep.sum() > 12 or k > reg.shape[0]: break
                        k += 2
                    reg[yy, mm[yy]] = np.median(src[lo:hi][keep], axis=0)
                b[y0:y1, x0:x1] = reg
            else:
              # glatt aus der Umgebung auffüllen (Telea-Inpainting)
              import cv2
              pad = 12
              Y0, Y1, X0, X1 = max(0, y0 - pad), min(H, y1 + pad), max(0, x0 - pad), min(W, x1 + pad)
              big = (b[Y0:Y1, X0:X1] * 255).round().astype(np.uint8)
              bm = np.zeros(big.shape[:2], np.uint8); bm[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = mm * 255
              out = cv2.inpaint(big[..., ::-1].copy(), bm, 9, cv2.INPAINT_TELEA)[..., ::-1]
              out = cv2.GaussianBlur(out, (0, 0), 2.2)
              big[bm > 0] = out[bm > 0]
              b[Y0:Y1, X0:X1] = big.astype(np.float64) / 255
              reg = b[y0:y1, x0:x1]
            m = mm
            ys, xs = np.nonzero(m); n = len(xs)
            qx0, qx1 = np.percentile(xs, [3, 97]) + x0; qy0, qy1 = np.percentile(ys, [3, 97]) + y0
            cx, cy = (qx0 + qx1) / 2, (qy0 + qy1) / 2; r = max(qx1 - qx0, qy1 - qy0) / 2 * 1.1
            diffs.append({'x': round(cx, 1), 'y': round(cy, 1), 'r': round(min(max(r, W * 0.035), W * 0.11), 1), 'text': d['text'], 'op': 'remove'})
            print(f'✓ {lv["id"]}: {d["text"]} ({n} Pixel entfernt)'); continue
        nh = np.full_like(h, ch['hue']) if 'hue' in ch else h + ch.get('shift', 0)
        ns = np.clip(s * ch.get('satMul', 1) if 'sat' not in ch else np.full_like(s, ch['sat']), 0, 1)
        nv = np.clip(v * ch.get('valMul', 1), 0, 1)
        new = hsv_to_rgb(nh, ns, nv)
        reg[m] = new[m]
        b[y0:y1, x0:x1] = reg
        ys, xs = np.nonzero(m)
        n = len(xs)
        if False:
            print(f'⚠ {lv["id"]}: Unterschied «{d["text"]}» betrifft nur {n} Pixel'); continue
        # Trefferfläche: Kreis um die geänderten Pixel (robust gegen Ausreisser)
        qx0, qx1 = np.percentile(xs, [3, 97]) + x0
        qy0, qy1 = np.percentile(ys, [3, 97]) + y0
        cx, cy = (qx0 + qx1) / 2, (qy0 + qy1) / 2
        r = max(qx1 - qx0, qy1 - qy0) / 2 * 1.1
        diffs.append({'x': round(cx, 1), 'y': round(cy, 1), 'r': round(min(max(r, W * 0.035), W * 0.11), 1), 'text': d['text'], 'op': d.get('op', 'color')})
        print(f'✓ {lv["id"]}: {d["text"]} ({n} Pixel, Mitte {cx:.0f}/{cy:.0f}, Radius {r:.0f})')
    Image.fromarray((a * 255).round().astype(np.uint8)).save(f'{OUT}/{lv["id"]}_a.jpg', quality=86, optimize=True)
    Image.fromarray((np.clip(b, 0, 1) * 255).round().astype(np.uint8)).save(f'{OUT}/{lv["id"]}_b.jpg', quality=86, optimize=True)
    levels.append({'id': lv['id'], 'name': lv['name'], 'w': W, 'h': H, 'a': f'levels/{lv["id"]}_a.jpg', 'b': f'levels/{lv["id"]}_b.jpg', 'ages': lv.get('ages', []), 'diffs': diffs})

old = []
try:
    old = [l for l in json.load(open(f'{OUT}/levels.json')) if l['id'] not in {x['id'] for x in levels}]
except Exception:
    pass
json.dump(old + levels, open(f'{OUT}/levels.json', 'w'), indent=1, ensure_ascii=False)
print(len(old) + len(levels), 'Bildpaare')
