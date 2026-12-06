"""Dense, clear frame capture for OS lectures.
usage: frames2.py video.mp4 out_dir [--every 2] [--analyze]
Regions (1920x1080 source): screen = right projector, board = middle sliding blackboards.
Change metric = fraction of signature pixels whose gray value changed > DPIX (sensitive to small new strokes / bullets).
"""
import argparse, os, re, subprocess, json, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont
REG = {"screen": (1240, 80, 1915, 485), "board": (480, 60, 1245, 500)}
SW, SH = 192, 112
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("out")
ap.add_argument("--every", type=float, default=2.0)
ap.add_argument("--stable", type=float, default=0.004)   # max changed-fraction vs next sample to count as stable
ap.add_argument("--th", default="screen:0.006,board:0.004")  # min changed-fraction vs last kept
ap.add_argument("--analyze", action="store_true")
a = ap.parse_args()
TH = {k: float(v) for k, v in (x.split(":") for x in a.th.split(","))}
os.makedirs(a.out, exist_ok=True)

def sigs(name, box):
    x1, y1, x2, y2 = box
    vf = (f"select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{a.every - 0.1})',showinfo,"
          f"crop={x2-x1}:{y2-y1}:{x1}:{y1},scale={SW}:{SH}:flags=area,format=gray")
    p = subprocess.run(["ffmpeg", "-hide_banner", "-skip_frame", "nokey", "-i", a.video, "-vf", vf,
                        "-vsync", "vfr", "-f", "rawvideo", "-"], capture_output=True)
    t = [float(x) for x in re.findall(rb"pts_time:([\d.]+)", p.stderr)]
    arr = np.frombuffer(p.stdout, np.uint8).reshape(-1, SH, SW).astype(np.int16)
    assert len(t) == len(arr), (len(t), len(arr))
    return np.array(t), arr

def frac(x, y, d=28):
    return (np.abs(x - y) > d).mean()

plan = {}
for name, box in REG.items():
    t, S = sigs(name, box)
    nxt = np.array([frac(S[i], S[i + 1]) for i in range(len(S) - 1)] + [0])
    if a.analyze:
        print(name, len(S), "next-diff pct:", np.percentile(nxt, [50, 75, 90, 95, 99]).round(4))
    keep, last = [], None
    for i in range(len(S)):
        if nxt[i] > a.stable: continue
        if last is None or frac(S[i], last) > TH[name]:
            keep.append(float(t[i])); last = S[i]
    plan[name] = keep
    print(name, "sampled", len(S), "kept", len(keep), flush=True)

kept = os.path.join(a.out, "kept"); os.makedirs(kept, exist_ok=True)
for name, ts in plan.items():
    x1, y1, x2, y2 = REG[name]
    for s in ts:
        si = int(s); fn = f"{kept}/{si//3600}h{si%3600//60:02d}m{si%60:02d}s_{name}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.3f}", "-i", a.video, "-frames:v", "1",
                        "-vf", f"crop={x2-x1}:{y2-y1}:{x1}:{y1}", "-q:v", "2", fn], check=True)
json.dump(plan, open(os.path.join(a.out, "plan.json"), "w"))

# contact sheets per region: 2 cols x 3 rows, cells at native width, red timestamp label
font = ImageFont.load_default(size=22) if hasattr(ImageFont, "load_default") else None
sh = os.path.join(a.out, "sheets"); os.makedirs(sh, exist_ok=True)
for name in REG:
    fs = sorted(glob.glob(f"{kept}/*_{name}.jpg"), key=lambda f: os.path.basename(f))
    cols, rows = 2, 3
    for k in range(0, len(fs), cols * rows):
        grp = fs[k:k + cols * rows]; ims = [Image.open(f) for f in grp]
        W, H = ims[0].size
        s = Image.new("RGB", (W * cols, (H + 30) * rows), "white"); d = ImageDraw.Draw(s)
        for j, (f, im) in enumerate(zip(grp, ims)):
            x, y = (j % cols) * W, (j // cols) * (H + 30)
            s.paste(im, (x, y + 30)); d.text((x + 6, y + 3), os.path.basename(f)[:-4], fill="red", font=font)
        s.save(f"{sh}/{name}_{k // (cols * rows):03d}.jpg", quality=88)
print("done")
