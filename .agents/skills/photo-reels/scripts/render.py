# LQ photo reel engine -- real showroom photos, slow depth push, headline tucked behind the sofa,
# self-drawing marker doodles that track the furniture, warm-light transitions, LQ end card. No generated imagery.
#
#   python render.py <work_dir> <spec.json> <out.mp4>
#   env: FRAME_H=1350 (4:5 feed version) | PLAN=1 (print layout + voiceover cues) | DESIGN=1 (grid frames to place doodles)
#        ONLY=a:b (render seconds a..b only) | GRAIN=0 (no film grain, for small share copies)
# work_dir must contain masks/<id>.png, masks/<id>_photo.jpg (masks.py), depth/<id>.npy (depth.py), fonts/PermanentMarker-Regular.ttf (setup.sh)
import sys, os, json, math, subprocess, zlib
import numpy as np, cv2
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

S = sys.argv[1]; SPEC_PATH = sys.argv[2]; OUT = sys.argv[3]          # work dir, spec.json, output.mp4
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
W, FPS = 1080, 30
H = int(os.environ.get('FRAME_H', '1920')); SC = H / 1920.0; CY = H / 2
BEBAS = os.path.join(REPO, "src/fonts/BebasNeue-Regular.woff2")
SWITZER = os.path.join(REPO, "src/fonts/Switzer-Regular.woff2")
MARK = f'{S}/fonts/PermanentMarker-Regular.ttf'
GREEN = (107, 178, 46); WHITE = (255, 255, 255); NIGHT = (19, 19, 17); LAMP = (244, 242, 236); FOG = (163, 160, 148)
F_HALF = 2077.0; ZN, ZF = 1.6, 30.0
OV = 0.6                                  # transition overlap (s)

# ------------------------------------------------------------------ shots ---------------------------------------------
# anchors: photo-space fractions (x, y). Doodle coordinates are offsets (design px at 1080x1920) from their anchor's
# screen position, so every mark stays glued to the furniture while the camera moves.
SPEC = json.load(open(SPEC_PATH))
OV = float(SPEC.get("transition", 0.6))   # transition length (s)
# Each shot: id = photo stem, cx = crop centre (0..1 of photo width), zoom/tz/tx/ty = camera start->end,
# lines = 2-line headline tucked behind the sofa, anchors = photo-space points (0..1) that doodles hang off,
# doodle coords are offsets in design px (1080x1920) from their anchor, so marks stay glued to the furniture.
SHOTS = SPEC["shots"]
END = dict({"address": "", "hours": "", "url": ""}, **SPEC["end"])

t = 0.0
for i, sh in enumerate(SHOTS):
    sh["start"] = t; t += sh["dur"] - OV
END["start"] = t; TOTAL = t + END["dur"]

# ------------------------------------------------------------------ photo + camera ------------------------------------
CACHE = {}
def photo(i, dim):
    key = ("p", i)
    if key not in CACHE:
        ph = Image.open(f"{S}/masks/{i}_photo.jpg").convert('RGB'); mk = Image.open(f"{S}/masks/{i}.png").convert('L')
        sofa = ImageEnhance.Contrast(ImageEnhance.Color(ph).enhance(1.08)).enhance(1.05)
        if dim is None:
            dark = ImageEnhance.Brightness(ImageEnhance.Contrast(ph).enhance(1.08)).enhance(0.52)
            dark = Image.blend(dark, Image.new('RGB', ph.size, (20, 22, 18)), 0.12)
        else:
            dark = ImageEnhance.Brightness(ImageEnhance.Contrast(ph).enhance(1.05)).enhance(dim)
        m = np.asarray(mk, np.float32)[..., None] / 255.0
        graded = np.asarray(dark, np.float32) * (1 - m) + np.asarray(sofa, np.float32) * m
        d = np.load(f"{S}/depth/{i}.npy"); lo, hi = np.percentile(d, 2), np.percentile(d, 98)
        dn = np.clip((d - lo) / (hi - lo), 0, 1); Z = 1.0 / (dn * (1 / ZN - 1 / ZF) + 1 / ZF)
        Z = cv2.GaussianBlur(Z.astype(np.float32), (0, 0), 1.5)
        CACHE[key] = (graded.astype(np.float32), m[..., 0].astype(np.float32), Z)
    return CACHE[key]
def cam(sh, u):
    l = lambda k, dflt=(0.0, 0.0): sh.get(k, dflt)[0] + (sh.get(k, dflt)[1] - sh.get(k, dflt)[0]) * u
    return dict(zoom=l("zoom"), tz=l("tz"), tx=l("tx"), ty=l("ty"))
def window(sh, c, ih, iw):
    hw = ih / c["zoom"]; ww = hw * W / H
    cxw = min(max(sh["cx"] * iw, ww / 2), iw - ww / 2); cyw = min(max(sh.get("cy", 0.5) * ih, hw / 2), ih - hw / 2)
    return cxw - ww / 2, cyw - hw / 2, ww, hw
def render_shot(sh, u):
    graded, m, Z = photo(sh["id"], sh.get("dim")); ih, iw = Z.shape; c = cam(sh, u); cc = np.array([iw / 2, ih / 2], np.float32)
    x0, y0, ww, hw = window(sh, c, ih, iw)
    gx, gy = np.meshgrid(np.linspace(x0, x0 + ww, W, dtype=np.float32), np.linspace(y0, y0 + hw, H, dtype=np.float32))
    px, py = gx.copy(), gy.copy()
    for _ in range(5):
        z = cv2.remap(Z, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); k = 1 - c["tz"] / z
        px = cc[0] + (gx - cc[0]) * k + F_HALF * c["tx"] / z; py = cc[1] + (gy - cc[1]) * k + F_HALF * c["ty"] / z
    bg = cv2.remap(graded, px, py, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    mm = cv2.remap(m, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return bg, mm
def anchor_photo_xy(sh, name):
    a = sh["anchors"][name]; graded, m, Z = photo(sh["id"], sh.get("dim")); ih, iw = Z.shape
    if a == "RED":
        ph = np.asarray(Image.open(f"{S}/masks/{sh['id']}_photo.jpg").convert('RGB')).astype(int)
        red = (ph[..., 0] > 150) & (ph[..., 1] < 70) & (ph[..., 2] < 80); ys, xs = np.where(red); return float(xs.mean()), float(ys.mean())
    return a[0] * iw, a[1] * ih
def to_screen(sh, P, u):
    graded, m, Z = photo(sh["id"], sh.get("dim")); ih, iw = Z.shape; c = cam(sh, u); cc = np.array([iw / 2, ih / 2])
    zP = float(Z[int(min(max(P[1], 0), ih - 1)), int(min(max(P[0], 0), iw - 1))]); k = 1 - c["tz"] / zP
    g = cc + (np.array(P) - cc - F_HALF * np.array([c["tx"], c["ty"]]) / zP) / k
    x0, y0, ww, hw = window(sh, c, ih, iw)
    return (g[0] - x0) / ww * W, (g[1] - y0) / hw * H

# ------------------------------------------------------------------ type ----------------------------------------------
FONTS = {}
def font(path, size):
    k = (path, int(size))
    if k not in FONTS: FONTS[k] = ImageFont.truetype(path, int(size))
    return FONTS[k]
def line_img(txt, size):
    key = ("line", txt, int(size))
    if key not in CACHE:
        f = font(BEBAS, size); bb = f.getbbox(txt); w, h = bb[2] + 60, bb[3] + 70
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).text((30, 20), txt, font=f, fill=(0, 0, 0, 255))
        sh = im.split()[3].filter(ImageFilter.GaussianBlur(18 * SC)).point(lambda v: int(v * 0.55))
        out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.putalpha(sh)
        ImageDraw.Draw(out).text((30, 20), txt, font=f, fill=WHITE + (255,))
        CACHE[key] = (out, bb)
    return CACHE[key]
def fit_size(lines, size):
    while size > 60 and max(font(BEBAS, size).getbbox(l)[2] for l in lines) > W - 90: size -= 6
    return size
def headline_layout(sh):
    key = ("layout", sh["id"])
    if key in CACHE: return CACHE[key]
    size = fit_size(sh["lines"], sh["size"] * SC); lead = int(size * 0.86)
    if "line_y" in sh: ys = [int(y * SC) for y in sh["line_y"]]
    else:
        tops = []
        for u in (0.25, 1.0):                                             # sofa top when text lands and at shot end
            _, mm = render_shot(sh, u); mb = mm > 0.5; cols = [c for c in range(150, W - 150) if mb[:, c].any()]
            tops.append(np.percentile([np.argmax(mb[:, c]) for c in cols], 30))
        top = float(np.mean(tops)); bb = font(BEBAS, size).getbbox(sh["lines"][-1]); gh = bb[3] - bb[1]
        y_last = top + 0.12 * gh - bb[3] - sh.get("lift", 0) * SC; ys = [int(y_last - lead * (len(sh["lines"]) - 1 - k)) for k in range(len(sh["lines"]))]
    CACHE[key] = (size, ys); return size, ys
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def smooth(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def draw_headline(canvas, sh, tl):
    size, ys = headline_layout(sh); out_a = 1 - smooth((tl - (sh["dur"] - OV - 0.25)) / 0.5); lift = -24 * SC * smooth((tl - (sh["dur"] - OV - 0.25)) / 0.5)
    for k, (txt, y) in enumerate(zip(sh["lines"], ys)):
        t0 = 0.12 + 0.2 * k; p = (tl - t0) / 0.75
        if p <= 0 or out_a <= 0: continue
        im, bb = line_img(txt, size); e = ease_out(p); a = smooth(p / 0.45) * out_a
        dy = (1 - e) * 0.62 * (bb[3] - bb[1]) + lift
        blur = 7 * SC * (1 - smooth(p / 0.7))
        if blur > 0.4: im = im.filter(ImageFilter.GaussianBlur(blur))
        if a < 1: im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * a)))
        canvas.alpha_composite(im, (int((W - bb[2]) / 2 - 30), int(y - 20 + dy)))
def draw_topline(canvas, sh, tl):
    if not sh.get("top"): return
    size, ys = headline_layout(sh); a = smooth((tl - 0.0) / 0.4) * (1 - smooth((tl - (sh["dur"] - OV - 0.25)) / 0.5))
    if a <= 0: return
    f = font(BEBAS, 70 * SC); txt = sh["top"]; w = f.getbbox(txt)[2]; y = max(int(125 * SC), ys[0] - int(70 * SC))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text(((W - w) // 2 + 3, y + 4), txt, font=f, fill=(0, 0, 0, int(170 * a))); lay = lay.filter(ImageFilter.GaussianBlur(5))
    ImageDraw.Draw(lay).text(((W - w) // 2, y), txt, font=f, fill=GREEN + (int(255 * a),)); canvas.alpha_composite(lay)

# ------------------------------------------------------------------ doodles ---------------------------------------------
def rng_for(*k): return np.random.default_rng(zlib.crc32(repr(k).encode()))       # deterministic hand-drawn wobble
def bez(p0, p1, p2, n=48):
    t = np.linspace(0, 1, n)[:, None]; p0, p1, p2 = map(np.array, (p0, p1, p2))
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
def partial(pts, p):
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = np.concatenate([[0], np.cumsum(seg)])
    target = L[-1] * min(max(p, 0), 1); k = int(np.searchsorted(L, target))
    if k <= 0: return pts[:1]
    if k >= len(pts): return pts
    f = (target - L[k - 1]) / max(seg[k - 1], 1e-6); return np.vstack([pts[:k], pts[k - 1] + (pts[k] - pts[k - 1]) * f])
def stroke(d, pts, col, w):
    pts = [tuple(map(float, p)) for p in pts]
    if len(pts) < 2: return
    d.line(pts, fill=col, width=int(w), joint='curve')
    for x, y in (pts[0], pts[-1]): d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)
def note_img(txt, size, rot):
    size = size * max(1.0, 0.86 / SC); key = ("note", txt, int(size), rot)
    if key not in CACHE:
        f = font(MARK, size); lines = txt.split("\n"); lh = int(size * 1.15)
        w = max(f.getbbox(l)[2] for l in lines) + 40; h = lh * len(lines) + 40
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        widths = []
        for j, l in enumerate(lines):
            d.text((23, 20 + j * lh + 4), l, font=f, fill=(0, 0, 0, 175)); d.text((20, 20 + j * lh), l, font=f, fill=WHITE + (255,))
            widths.append(f.getbbox(l)[2] + 26)
        CACHE[key] = (im, widths, lh)
    return CACHE[key]
def draw_doodles(sh, tl, u, ref):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shad = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay); ds = ImageDraw.Draw(shad)
    fade = 1 - smooth((tl - (sh["dur"] - OV - 0.25)) / 0.45)
    if fade <= 0: return None
    for j, dd in enumerate(sh["doodles"]):
        p = (tl - dd["t"]) / dd["d"]
        if p <= 0: continue
        ax, ay = to_screen(sh, anchor_photo_xy(sh, dd["a"]), u)
        rx, ry = ref[dd["a"]]                                          # anchor position at design time
        ox, oy = ax, ay
        o = lambda q: (ox + q[0] * SC, oy + q[1] * SC)
        col = GREEN + (int(255 * fade),); sc_ = (0, 0, 0, int(150 * fade)); w = 10 * SC
        k = dd["k"]; r = rng_for(sh["id"], j)
        if k == "circle":
            ts = np.linspace(-0.35, 2 * math.pi + 0.45, 80)
            pts = [o((dd["rx"] * (1 + 0.04 * math.sin(3 * a)) * math.cos(a) + r.normal(0, 0.8), dd["ry"] * math.sin(a) + 7 * a / (2 * math.pi) + r.normal(0, 0.8))) for a in ts]
            q = partial(pts, ease_out(p)); stroke(ds, q, sc_, w + 6 * SC); stroke(d, q, col, w)
        elif k == "arrow":
            pts = [o(q) for q in bez(dd["p0"], dd["c"], dd["p1"])]; pl = ease_out(min(p / 0.8, 1)); q = partial(pts, pl)
            stroke(ds, q, sc_, w + 6 * SC); stroke(d, q, col, w)
            if p > 0.8:
                hp = ease_out((p - 0.8) / 0.2); end = np.array(pts[-1]); prv = np.array(pts[-5]); ang = math.atan2(*(end - prv)[::-1]); L = 40 * SC
                for s in (-0.5, 0.5):
                    tip = end - L * hp * np.array([math.cos(ang + s), math.sin(ang + s)])
                    stroke(ds, [end, tip], sc_, w + 6 * SC); stroke(d, [end, tip], col, w)
        elif k == "note":
            im, widths, lh = note_img(dd["txt"], dd["size"] * SC, dd["rot"]); n = len(widths); prog = ease_out(p) * n
            mask = Image.new('L', im.size, 0); md = ImageDraw.Draw(mask)
            for jj in range(n):
                f = min(max(prog - jj, 0), 1)
                if f > 0: md.rectangle([0, 14 + jj * lh, int(widths[jj] * f) + 6, 14 + (jj + 1) * lh + 8], fill=int(255 * fade))
            im2 = im.copy(); im2.putalpha(Image.fromarray(np.minimum(np.asarray(im.split()[3]), np.asarray(mask))))
            im2 = im2.rotate(dd["rot"], expand=True, resample=Image.BICUBIC); x, y = o((dd["dx"], dd["dy"]))
            lay.alpha_composite(im2, (int(x), int(y)))
        elif k == "star":
            cx, cy = o((dd["dx"], dd["dy"])); R = dd["r"] * SC
            pts = [(cx + R * (1 if i % 2 == 0 else 0.45) * math.sin(i * math.pi / 5), cy - R * (1 if i % 2 == 0 else 0.45) * math.cos(i * math.pi / 5)) for i in range(11)]
            q = partial(pts, ease_out(p)); stroke(ds, q, sc_, w * 0.9 + 6 * SC); stroke(d, q, col, w * 0.9)
        elif k == "sparkle":
            for m_, (sx, sy) in enumerate(dd["pts"]):
                pp = ease_out((p - 0.25 * m_) / 0.5)
                if pp <= 0: continue
                cx, cy = o((sx, sy)); R = (26 + 10 * (m_ % 2)) * SC * (0.6 + 0.4 * pp) * (1 + 0.08 * math.sin(6 * tl + m_))
                for a in (0, math.pi / 2):
                    seg = [(cx - R * math.cos(a), cy - R * math.sin(a)), (cx + R * math.cos(a), cy + R * math.sin(a))]
                    stroke(ds, seg, sc_, w * 0.8 + 5 * SC); stroke(d, seg, WHITE + (int(255 * fade * pp),), w * 0.8)
        elif k == "zzz":
            for m_, (zx, zy, zs) in enumerate([(0, 0, 54), (60, -80, 70), (135, -180, 88)]):
                pp = (p - 0.3 * m_) / 0.45
                if pp <= 0: continue
                s_ = 0.6 + 0.4 * ease_out(pp) + 0.1 * math.sin(math.pi * min(pp, 1)); fz = font(MARK, zs * SC * s_)
                fl = -10 * SC * max(tl - dd["t"] - 0.3 * m_, 0); x, y = o((zx + 6 * math.sin(2 * tl + m_), zy + fl / SC))
                a_ = int(255 * fade * smooth(pp / 0.5))
                d.text((x + 3, y + 4), "z", font=fz, fill=(0, 0, 0, int(a_ * 0.65))); d.text((x, y), "z", font=fz, fill=GREEN + (a_,))
    shad = shad.filter(ImageFilter.GaussianBlur(4 * SC)); shad.alpha_composite(lay); return shad

# ------------------------------------------------------------------ finishing --------------------------------------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1 - 0.42 * np.clip(np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2) - 0.55, 0, 1) ** 1.5, 0, 1)[..., None]
def leak(w, seed):
    r = np.random.default_rng(seed); out = np.zeros((H, W, 3), np.float32)
    for k in range(3):
        cx = (-0.3 + 1.6 * w) * W + r.uniform(-200, 200); cy = r.uniform(0.15, 0.55) * H; rad = r.uniform(0.25, 0.40) * W
        col = np.array([255, r.uniform(150, 200), r.uniform(80, 130)], np.float32)
        out += np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * rad ** 2)))[..., None] * col
    return np.clip(out, 0, 255) / 255.0
WASH = np.ones((H, W, 3), np.float32) * np.array([1.0, 0.86, 0.70], np.float32)
def finish(arr, fi):
    a = arr * VIG; a[..., 0] *= 1.03; a[..., 2] *= 0.97; a = a * 0.965 + 6
    a += np.random.default_rng(fi).standard_normal((H, W, 1)).astype(np.float32) * float(os.environ.get("GRAIN", "4.0"))
    return np.clip(a, 0, 255).astype(np.uint8)

LOGO = Image.open(os.path.join(REPO, "assets/source/logo/lq-logo.png")).convert('RGBA')
def endcard(tl):
    img = Image.new('RGBA', (W, H), NIGHT + (255,)); d = ImageDraw.Draw(img); s = 0.80 if H < 1900 else 1.0
    Y = lambda y: int(CY + (y - 960) * s)
    p = smooth(tl / 1.0); lw = int(780 * s * (1.05 - 0.05 * p)); lh = int(lw * LOGO.height / LOGO.width)
    lg = LOGO.resize((lw, lh), Image.LANCZOS); lg.putalpha(lg.split()[3].point(lambda v: int(v * smooth(tl / 0.5)))); img.alpha_composite(lg, ((W - lw) // 2, Y(560) - lh // 2))
    def fa(t0): return smooth((tl - t0) / 0.6)
    def ctext(y, txt, f, col, a):
        if a > 0: w = d.textbbox((0, 0), txt, font=f)[2]; d.text(((W - w) // 2, Y(y) + int(16 * (1 - a))), txt, font=f, fill=col + (int(255 * a),))
    a = fa(0.35); ctext(850, END["l1"], font(BEBAS, 120 * s), LAMP, a); ctext(970, END["l2"], font(BEBAS, 120 * s), LAMP, a)
    gw = int(280 * fa(0.5)); d.rectangle([(W - gw) // 2, Y(1122), (W + gw) // 2, Y(1134)], fill=GREEN + (255,))
    a = fa(0.75); ctext(1180, END["address"], font(SWITZER, 50 * s), FOG, a); ctext(1248, END["hours"], font(SWITZER, 50 * s), FOG, a)
    a = fa(0.95); ctext(1360, END["url"], font(BEBAS, 86 * s), GREEN, a)
    return np.asarray(img.convert('RGB'), np.float32)

REF = {}
def refs(sh):
    if sh["id"] not in REF: REF[sh["id"]] = {a: to_screen(sh, anchor_photo_xy(sh, a), 0.3) for a in sh["anchors"]}
    return REF[sh["id"]]
def shot_frame(i, t):
    sh = SHOTS[i]; tl = t - sh["start"]; u = min(max(tl / sh["dur"], 0), 1)
    bg, mm = render_shot(sh, u)
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0)); draw_headline(canvas, sh, tl)
    c = np.asarray(canvas, np.float32); al = c[..., 3:4] / 255.0
    comp = bg * (1 - al) + c[..., :3] * al
    if sh.get("occlude", True): comp = comp * (1 - mm[..., None]) + bg * mm[..., None]
    top = Image.new('RGBA', (W, H), (0, 0, 0, 0)); draw_topline(top, sh, tl)
    dl = draw_doodles(sh, tl, u, refs(sh))
    if dl is not None: top.alpha_composite(dl)
    tp = np.asarray(top, np.float32); ta = tp[..., 3:4] / 255.0
    return comp * (1 - ta) + tp[..., :3] * ta
def frame(fi):
    t = fi / FPS
    act = [i for i, sh in enumerate(SHOTS) if sh["start"] <= t < sh["start"] + sh["dur"]]
    in_end = t >= END["start"]
    if not act and in_end: arr = endcard(t - END["start"])
    elif len(act) == 1 and not in_end: arr = shot_frame(act[0], t)
    else:
        if in_end: a_i, nxt = act[-1], None; w = (t - END["start"]) / OV
        else: a_i, nxt = act[0], act[1]; w = (t - SHOTS[nxt]["start"]) / OV
        w = min(max(w, 0), 1); ws = smooth((w - 0.40) / 0.20)            # swap happens under the brightest moment
        A = shot_frame(a_i, t) if ws < 1 else None; B = (endcard(t - END["start"]) if nxt is None else shot_frame(nxt, t)) if ws > 0 else None
        arr = A if B is None else (B if A is None else A * (1 - ws) + B * ws)
        env = math.sin(math.pi * w) ** 1.4
        L = np.clip(leak(w, 11 + a_i) * 0.38 + WASH * 0.50, 0, 1) * env; arr = 255 - (255 - arr) * (1 - L)
    return finish(arr, fi).tobytes()

if __name__ == "__main__":
    if os.environ.get("PLAN"):
        for sh in SHOTS: print(sh["id"], round(sh["start"], 2), headline_layout(sh), {k: tuple(round(v) for v in p) for k, p in refs(sh).items()})
        print('total', round(TOTAL, 2), 'end at', round(END["start"], 2))
        print('voiceover cues:'); [print(f"  {sh['start']:5.1f}s  {' '.join(sh['lines'])}") for sh in SHOTS]; print(f"  {END['start']:5.1f}s  end card"); sys.exit()
    if os.environ.get("DESIGN"):
        for sh in SHOTS:
            bg, mm = render_shot(sh, 0.3); im = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
            for g in range(0, W, 100): d.line([(g, 0), (g, H)], fill=(0, 200, 255)); d.text((g + 3, 3), str(g), fill=(255, 255, 0))
            for g in range(0, H, 100): d.line([(0, g), (W, g)], fill=(0, 200, 255)); d.text((3, g + 3), str(g), fill=(255, 255, 0))
            for k, (x, y) in refs(sh).items(): d.ellipse([x - 12, y - 12, x + 12, y + 12], outline=(255, 0, 0), width=4); d.text((x + 14, y), k, fill=(255, 0, 0))
            os.makedirs(f"{S}/design", exist_ok=True); im.save(f"{S}/design/{sh['id']}.jpg", quality=85)
        print("design frames written to", f"{S}/design/")
        sys.exit()
    nf = int(round(TOTAL * FPS)); rg = os.environ.get("ONLY")
    frames = range(nf) if not rg else range(int(float(rg.split(':')[0]) * FPS), min(nf, int(float(rg.split(':')[1]) * FPS)))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for buf in pool.imap(frame, frames, chunksize=3): p.stdin.write(buf)
    p.stdin.close(); p.wait(); print('rendered', len(frames), 'frames', round(len(frames) / FPS, 2), 's of', round(TOTAL, 2))
