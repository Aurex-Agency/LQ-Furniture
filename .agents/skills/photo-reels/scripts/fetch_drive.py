# Download every photo in a Google Drive folder listing.
#   python fetch_drive.py <listing.json | listing.tsv> <out_dir>
# listing.json = the raw result of the Google Drive search_files tool with query  parentId = '<folder id>'
#               (when the tool result is too big it is saved to a file; pass that file).
# listing.tsv  = lines of "<file id>\t<file name>".
# The folder must be shared as "anyone with the link" (that is how the client shares it); otherwise use the
# Drive download_file_content tool per file instead.
import sys, os, json, subprocess
from concurrent.futures import ThreadPoolExecutor

src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
if src.endswith(".json"):
    files = [(f["id"], f["title"]) for f in json.load(open(src))["files"]
             if f.get("mimeType", "").startswith("image/") or f["title"].lower().endswith((".heic", ".jpg", ".jpeg", ".png"))]
else:
    files = [tuple(l.rstrip("\n").split("\t", 1)) for l in open(src) if "\t" in l]

def get(item):
    fid, name = item; dst = os.path.join(out, os.path.basename(name))
    if os.path.exists(dst) and os.path.getsize(dst) > 10000: return name, "skip"
    url = f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t"
    subprocess.run(["curl", "-sSL", "--retry", "3", "-o", dst, url], check=False)
    head = open(dst, "rb").read(64) if os.path.exists(dst) else b""
    if b"<html" in head.lower() or b"<!doctype" in head.lower():
        os.remove(dst); return name, "FAILED (got a web page: folder is probably not link-shared)"
    return name, f"{os.path.getsize(dst)//1024} KB"

with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(get, files))
bad = [r for r in res if r[1].startswith("FAILED")]
print(f"{len(res) - len(bad)} of {len(res)} files ready in {out}")
for name, msg in bad: print("  ", name, msg)
