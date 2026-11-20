# Depth map per chosen photo, so the slow camera push has real parallax (sofa moves against the wall).
#   python depth.py <work_dir> IMG_0514,IMG_0490,...
# Depth Anything V2 Small (transformers pipeline, CPU, ~3 s per photo). Writes <work>/depth/<id>.npy at the same
# half resolution as masks/<id>_photo.jpg.
import sys, os, numpy as np, torch
from PIL import Image
from transformers import pipeline

WORK = sys.argv[1]; ids = sys.argv[2].split(","); torch.set_num_threads(4); os.makedirs(f"{WORK}/depth", exist_ok=True)
pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device="cpu")
for i in ids:
    im = Image.open(f"{WORK}/jpg/{i}.jpg").convert("RGB"); im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    d = pipe(im)["predicted_depth"].squeeze().numpy().astype(np.float32)
    d = np.array(Image.fromarray(d).resize(im.size, Image.BICUBIC)); np.save(f"{WORK}/depth/{i}.npy", d)
    print(i, "depth", d.shape, flush=True)
