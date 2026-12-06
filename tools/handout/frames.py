"""从回放视频截取画面、去重、拼成缩略图拼版，供 Claude 读图。
用法:
  python3 frames.py <video.mp4> <out_dir> --preset <probstat|linalg-zhang|linalg-kan|os|network|toc>
  自定义区域: --regions "screen:1230,70,1910,490;board:480,150,940,460" --every 6 --th 6
区域坐标都是原始 1920x1080 画面里的像素 (x1,y1,x2,y2)。换课程/教室时先截一张全图看坐标。
输出:
  out_dir/kept/<h>h<mm>m<ss>s_<区域>.jpg  去重后的画面（原始分辨率裁剪）
  out_dir/sheets/sheetNN.jpg               拼版，左上角红字是时间戳_区域；先读拼版，看不清再开 kept/ 原图
"""
import argparse, glob, os, re, shutil, subprocess
import numpy as np
from PIL import Image, ImageDraw

PRESETS = {
    # 区域名: 裁剪框；every: 最小取帧间隔秒；th: 去重阈值；sheet: (列, 行, 每格宽)
    # 概率论（王勇）：正面机位，纯板书，左右两组上下推拉黑板
    "probstat": {"regions": {"L": (0, 0, 960, 740), "R": (960, 0, 1920, 740)}, "every": 20, "th": 5, "sheet": (2, 2, 960)},
    # 线性代数（张巍 38200）：正面机位，纯板书，左右两组黑板
    "linalg-zhang": {"regions": {"L": (0, 40, 880, 780), "R": (880, 40, 1780, 780)}, "every": 20, "th": 5, "sheet": (2, 2, 880)},
    # 线性代数（阚海斌 38087）：教室后方机位，四列黑板，字较小，只能原尺寸看
    "linalg-kan": {"regions": {"c1": (20, 70, 450, 600), "c2": (500, 70, 920, 600), "c3": (980, 70, 1390, 600), "c4": (1450, 70, 1870, 600)},
                   "every": 20, "th": 5, "sheet": (4, 2, 430)},
    # 操作系统（谢志鹏）：后方机位，右侧投影 PPT + 中间小黑板
    "os": {"regions": {"screen": (1230, 70, 1910, 490), "board": (480, 150, 940, 460)}, "every": 6, "th": 6, "sheet": (2, 4, 680)},
    # 计算机网络（陈阳）：正面机位，右侧投影中文 PPT（右上角被投影仪挡住一小块），左侧黑板基本不用
    "network": {"regions": {"screen": (800, 80, 1890, 710)}, "every": 6, "th": 6, "sheet": (2, 4, 640)},
    # 计算理论（李元）：机位正对投影幕
    "toc": {"regions": {"screen": (120, 80, 1860, 780)}, "every": 3, "th": 6, "sheet": (2, 4, 640)},
}
PRESETS["board"] = PRESETS["probstat"]; PRESETS["slides"] = PRESETS["toc"]
ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("out")
ap.add_argument("--preset", choices=PRESETS, default="board")
ap.add_argument("--regions"); ap.add_argument("--every", type=float); ap.add_argument("--th", type=float)
a = ap.parse_args()
P = dict(PRESETS[a.preset])
if a.regions:
    P["regions"] = {k: tuple(map(int, v.split(","))) for k, v in (r.split(":") for r in a.regions.split(";"))}
every = a.every or P["every"]; th = a.th or P["th"]
raw, kept, sheets = (os.path.join(a.out, d) for d in ("raw", "kept", "sheets"))
for d in (raw, kept, sheets): os.makedirs(d, exist_ok=True)

# 只解码关键帧（本批视频约每 3 秒一个），保持原始分辨率；再按最小间隔筛选。showinfo 打印每帧的真实时间。
vf = f"select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{every})',showinfo"
r = subprocess.run(["ffmpeg", "-hide_banner", "-y", "-skip_frame", "nokey", "-i", a.video, "-vf", vf,
                    "-vsync", "vfr", "-q:v", "3", f"{raw}/f_%05d.jpg"], capture_output=True, text=True)
times = [float(t) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]
files = sorted(glob.glob(f"{raw}/f_*.jpg"))
assert files and len(files) == len(times), (len(files), len(times), r.stderr[-500:])

def sig(img, box):
    return np.asarray(img.crop(box).convert("L").resize((96, 64)), dtype=np.float32)

n = 0
for name, box in P["regions"].items():
    vs = [sig(Image.open(f), box) for f in files]
    last = None
    for i, f in enumerate(files):
        # 只要“稳定”的画面：与下一帧几乎一样（避开翻页、推黑板、老师走过）
        if i + 1 < len(files) and np.abs(vs[i] - vs[i + 1]).mean() >= 4:
            continue
        # 与上一张保留的同区域画面差异够大才保留（换页 / 板书有新内容）
        if last is None or np.abs(vs[i] - last).mean() > th:
            s = int(times[i])
            Image.open(f).crop(box).save(f"{kept}/{s//3600}h{s%3600//60:02d}m{s%60:02d}s_{name}.jpg", quality=90)
            last = vs[i]; n += 1

fs = sorted(glob.glob(f"{kept}/*.jpg"))
cols, rows, W = P["sheet"]
for k in range(0, len(fs), cols * rows):
    group = fs[k:k + cols * rows]
    cells = [Image.open(f) for f in group]
    H = max(int(W * c.height / c.width) for c in cells)
    s = Image.new("RGB", (W * cols, (H + 24) * rows), "white"); d = ImageDraw.Draw(s)
    for j, (f, im) in enumerate(zip(group, cells)):
        x, y = (j % cols) * W, (j // cols) * (H + 24)
        s.paste(im.resize((W, int(W * im.height / im.width))), (x, y + 24))
        d.text((x + 6, y + 6), os.path.basename(f)[:-4], fill="red")
    s.save(f"{sheets}/sheet{k // (cols * rows):02d}.jpg", quality=85)
shutil.rmtree(raw)
print(f"sampled {len(files)} frames, kept {n}, sheets in {sheets}")
