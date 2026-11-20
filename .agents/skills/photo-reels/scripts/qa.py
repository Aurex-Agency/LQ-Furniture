# Look at a render the way the viewer will, and measure that it plays smoothly.
#   python qa.py <video.mp4> <sheet.jpg> [t1,t2,...]
# Default times: each shot's settled moment (start + 2.6 s) and every transition midpoint, read from the spec
# timing printed by `PLAN=1 render.py`; pass explicit times to override. Prints frozen-frame count and the
# biggest frame-to-frame change (anything over ~30 outside the end-card fade is a visible jump).
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw

v, out = sys.argv[1], sys.argv[2]
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-show_entries", "format=duration", "-of", "csv=p=0", v],
                       capture_output=True, text=True).stdout.split()
w, h = map(int, probe[0].split(",")); dur = float(probe[1])
ts = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else list(np.round(np.linspace(0.5, dur - 0.3, 14), 2))
ts = [t for t in ts if t < dur - 0.05] or [round(dur / 2, 2)]          # ignore times past the end of the clip
tw = 216; th = int(tw * h / w); tiles = []
for t in ts:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-vf", f"scale={tw}:{th}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if len(r) < tw * th * 3: continue
    im = Image.frombytes("RGB", (tw, th), r); ImageDraw.Draw(im).text((4, 4), f"{t:.1f}s", fill=(255, 0, 0)); tiles.append(im)
cols = min(len(tiles), 7); rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (tw * cols, th * rows)); [sheet.paste(t, ((i % cols) * tw, (i // cols) * th)) for i, t in enumerate(tiles)]; sheet.save(out, quality=86)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", "scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(-1, 96, 54).astype(np.float32); m = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))
print(f"{w}x{h} {dur:.1f}s | frozen frames {int((m < 0.02).sum())} | biggest frame change {m.max():.1f} at {np.argmax(m) / 30:.2f}s | sheet: {out}")
