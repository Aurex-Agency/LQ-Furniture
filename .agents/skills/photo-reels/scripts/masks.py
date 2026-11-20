# Outline the hero sofa in each chosen photo so the headline can sit BEHIND it.
#   python masks.py <work_dir> IMG_0514,IMG_0490,...
# Mask2Former (COCO panoptic, built into transformers) finds the largest couch + its pillows + touching sectional pieces.
# Writes <work>/masks/<id>.png (soft mask) and <work>/masks/<id>_photo.jpg (half-res photo the renderer uses),
# plus <work>/masks/preview.jpg: each photo with the mask tinted pink and a 0.1 grid, for choosing cx and anchors.
import sys, os, numpy as np, torch
from PIL import Image, ImageFilter, ImageDraw
from scipy import ndimage
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation

WORK = sys.argv[1]; ids = sys.argv[2].split(","); torch.set_num_threads(4); os.makedirs(f"{WORK}/masks", exist_ok=True)
name = "facebook/mask2former-swin-base-coco-panoptic"
proc = AutoImageProcessor.from_pretrained(name); model = Mask2FormerForUniversalSegmentation.from_pretrained(name).eval(); labels = model.config.id2label
tiles = []
for i in ids:
    im = Image.open(f"{WORK}/jpg/{i}.jpg").convert("RGB"); im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS); W, H = im.size
    with torch.no_grad(): out = model(**proc(images=im, return_tensors="pt"))
    res = proc.post_process_panoptic_segmentation(out, target_sizes=[(H, W)], label_ids_to_fuse=set())[0]
    seg = res["segmentation"].numpy(); info = res["segments_info"]
    couches = [s for s in info if labels[s["label_id"]] == "couch" and s["score"] > 0.6]
    if not couches: print(i, "NO SOFA FOUND - pick another photo"); continue
    hero = max(couches, key=lambda s: (seg == s["id"]).sum()); m = seg == hero["id"]
    ys, xs = np.where(m); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max(); hh = y1 - y0
    for s in info:
        if s["id"] == hero["id"]: continue
        lab = labels[s["label_id"]]; sm = seg == s["id"]; sy, sx = np.where(sm)
        inside = x0 - 30 < sx.mean() < x1 + 30 and y0 - 30 < sy.mean() < y1 + 30
        if lab == "pillow" and inside: m |= sm
        if lab == "couch" and inside and sy.max() > y1 - 0.25 * hh: m |= sm
    lab_, n = ndimage.label(m)
    if n > 1:
        sz = ndimage.sum(m, lab_, range(1, n + 1)); m = np.isin(lab_, [k + 1 for k, v in enumerate(sz) if v > 0.08 * sz.max()])
    m = ndimage.binary_fill_holes(ndimage.binary_opening(m, structure=np.ones((9, 9))))
    mk = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    mk.save(f"{WORK}/masks/{i}.png"); im.save(f"{WORK}/masks/{i}_photo.jpg", quality=94)
    print(i, "sofa found, score", round(hero["score"], 2), "covers", f"{m.mean():.0%}", "of the photo", flush=True)
    pv = im.resize((714, 536)); pm = mk.resize((714, 536)); comp = Image.composite(Image.blend(pv, Image.new("RGB", pv.size, (255, 0, 180)), 0.35), pv, pm)
    d = ImageDraw.Draw(comp)
    for k in range(1, 10):
        x, y = 714 * k // 10, 536 * k // 10
        d.line([(x, 0), (x, 536)], fill=(0, 200, 255)); d.line([(0, y), (714, y)], fill=(0, 200, 255))
        d.text((x + 2, 2), f"{k / 10:.1f}", fill=(255, 255, 0)); d.text((2, y + 2), f"{k / 10:.1f}", fill=(255, 255, 0))
    d.text((6, 520), i, fill=(255, 255, 0)); tiles.append(comp)
if tiles:
    cols = 2; sheet = Image.new("RGB", (714 * cols, 536 * ((len(tiles) + 1) // cols)))
    for k, t in enumerate(tiles): sheet.paste(t, ((k % cols) * 714, (k // cols) * 536))
    sheet.save(f"{WORK}/masks/preview.jpg", quality=86); print("preview:", f"{WORK}/masks/preview.jpg")
