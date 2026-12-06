"""从回放视频截取画面、去重、拼成缩略图拼版，供 Claude 读图。
用法:
  python3 frames.py <video.mp4> <out_dir> --mode board   # 板书课（如概率论 王勇）
  python3 frames.py <video.mp4> <out_dir> --mode slides  # 投影课件课
输出:
  out_dir/kept/<h>h<mm>m<ss>s_<区域>.jpg  去重后的画面（原始分辨率裁剪）
  out_dir/sheets/sheetNN.jpg               拼版（每张 2x2 或 2x4），读图时先看拼版，需要细节再看 kept/ 原图
"""
import argparse, glob, os, shutil, subprocess
import numpy as np
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("out")
ap.add_argument("--mode", choices=["board", "slides"], default="board")
ap.add_argument("--every", type=float, default=None, help="board 模式的取帧间隔秒数，默认 20")
ap.add_argument("--th", type=float, default=None, help="去重阈值（灰度平均差），默认 board 5 / slides 6")
a = ap.parse_args()
raw = os.path.join(a.out, "raw"); kept = os.path.join(a.out, "kept"); sheets = os.path.join(a.out, "sheets")
for d in (raw, kept, sheets): os.makedirs(d, exist_ok=True)

if a.mode == "slides":
    # 只解码关键帧（约每 3 秒一帧），很快；缩到 960 宽已足够读投影课件
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-skip_frame", "nokey", "-i", a.video,
                    "-vsync", "vfr", "-frame_pts", "1", "-vf", "scale=960:-1", "-q:v", "4",
                    f"{raw}/k_%08d.jpg"], check=True)
    # 文件名里是 pts；本批视频 time_base 对应约 30 单位/秒，用 ffprobe 核对
    files = sorted(glob.glob(f"{raw}/k_*.jpg"))
    times = [int(os.path.basename(f)[2:10]) / 30 for f in files]
    regions = {"screen": (60, 40, 930, 390)}   # 960x540 画面中投影幕的大致位置，换教室要重新看一张图确认
    th = a.th or 6
else:
    # 板书要原始 1920x1080 才看得清粉笔字；按固定间隔取帧
    every = a.every or 20
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf", f"fps=1/{every}",
                    "-q:v", "3", f"{raw}/f_%05d.jpg"], check=True)
    files = sorted(glob.glob(f"{raw}/f_*.jpg"))
    times = [i * every for i in range(len(files))]
    # 1920x1080 画面中左右两组黑板（上下两块可推拉），分别去重
    regions = {"L": (0, 0, 960, 740), "R": (960, 0, 1920, 740)}
    th = a.th or 5

def sig(img, box):
    return np.asarray(img.crop(box).convert("L").resize((96, 74)), dtype=np.float32)

imgs = [Image.open(f) for f in files]
n_kept = 0
for name, box in regions.items():
    vs = [sig(im, box) for im in imgs]
    last = None
    for i in range(len(files)):
        # 只要“稳定”的画面：与下一帧几乎一样（避开翻页/推黑板/老师走过时的模糊帧）
        if i + 1 < len(files) and np.abs(vs[i] - vs[i + 1]).mean() >= 4:
            continue
        if last is None or np.abs(vs[i] - last).mean() > th:
            sec = int(times[i])
            imgs[i].crop(box).save(f"{kept}/{sec//3600}h{sec%3600//60:02d}m{sec%60:02d}s_{name}.jpg", quality=90)
            last = vs[i]; n_kept += 1
    # 板书：老师擦黑板前的最后一版最完整，上面的规则在内容变化时就会保留新版本；
    # 被老师挡住的部分一般能在相邻几张里补全

# 拼版：板书 2x2（每格 960 宽），课件 2x4（每格 640 宽）
fs = sorted(glob.glob(f"{kept}/*.jpg"))
cols, rows, W = (2, 2, 960) if a.mode == "board" else (2, 4, 640)
for k in range(0, len(fs), cols * rows):
    cells = [Image.open(f) for f in fs[k:k + cols * rows]]
    H = int(W * cells[0].height / cells[0].width)
    s = Image.new("RGB", (W * cols, (H + 24) * rows), "white"); d = ImageDraw.Draw(s)
    for j, (f, im) in enumerate(zip(fs[k:k + cols * rows], cells)):
        x, y = (j % cols) * W, (j // cols) * (H + 24)
        s.paste(im.resize((W, H)), (x, y + 24)); d.text((x + 6, y + 6), os.path.basename(f)[:-4], fill="red")
    s.save(f"{sheets}/sheet{k // (cols * rows):02d}.jpg", quality=85)
shutil.rmtree(raw)
print(f"kept {n_kept} frames, {len(fs)} files, sheets in {sheets}")
