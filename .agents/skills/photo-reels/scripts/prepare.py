# Convert a batch of showroom photos (HEIC/JPG/PNG) into the working set and make labeled contact sheets.
#   python prepare.py <photos_dir> <work_dir>
# Writes <work>/jpg/<stem>.jpg (upright, full res), <work>/thumbs/<stem>.jpg (800px), <work>/meta.json
# (sorted by capture time = the order the photographer walked the floor) and <work>/sheets/sheet_N.jpg.
import sys, os, glob, json
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageOps, ImageDraw, ImageFont
from PIL.ExifTags import TAGS, IFD
try:
    import pillow_heif; pillow_heif.register_heif_opener()
except ImportError:
    pass

SRC, WORK = sys.argv[1], sys.argv[2]
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
for d in ("jpg", "thumbs", "sheets"): os.makedirs(os.path.join(WORK, d), exist_ok=True)

def one(path):
    im = Image.open(path); sub = im.getexif().get_ifd(IFD.Exif); s = {TAGS.get(k, k): v for k, v in sub.items()}
    im = ImageOps.exif_transpose(im).convert("RGB"); stem = os.path.splitext(os.path.basename(path))[0]
    im.save(f"{WORK}/jpg/{stem}.jpg", quality=92)
    t = im.copy(); t.thumbnail((800, 800)); t.save(f"{WORK}/thumbs/{stem}.jpg", quality=85)
    return dict(name=stem, w=im.width, h=im.height, time=str(s.get("DateTimeOriginal", "")), f35=s.get("FocalLengthIn35mmFilm"))

if __name__ == "__main__":
    paths = sorted(p for p in glob.glob(os.path.join(SRC, "*")) if p.lower().endswith((".heic", ".jpg", ".jpeg", ".png")))
    with ProcessPoolExecutor(4) as ex: rows = list(ex.map(one, paths))
    rows.sort(key=lambda r: (r["time"], r["name"])); json.dump(rows, open(f"{WORK}/meta.json", "w"), indent=1)
    try: font = ImageFont.truetype(os.path.join(REPO, "src/fonts/BebasNeue-Regular.woff2"), 28)
    except Exception: font = ImageFont.load_default()
    cols, per, cw, ch = 6, 24, 330, 248
    for si in range(0, len(rows), per):
        chunk = rows[si:si + per]; sheet = Image.new("RGB", (cols * cw, ((len(chunk) + cols - 1) // cols) * ch), "black"); d = ImageDraw.Draw(sheet)
        for i, r in enumerate(chunk):
            im = Image.open(f"{WORK}/thumbs/{r['name']}.jpg"); im.thumbnail((cw - 4, ch - 4)); x, y = (i % cols) * cw, (i // cols) * ch
            sheet.paste(im, (x + 2, y + 2)); d.rectangle([x + 2, y + 2, x + 200, y + 32], fill="black")
            d.text((x + 6, y + 4), f"{r['name']} {r['time'][-8:-3]}", fill="yellow", font=font)
        sheet.save(f"{WORK}/sheets/sheet_{si // per + 1}.jpg", quality=85)
    landscape = sum(r["w"] > r["h"] for r in rows)
    print(f"{len(rows)} photos ({landscape} landscape) -> {WORK}/jpg ; contact sheets in {WORK}/sheets")
