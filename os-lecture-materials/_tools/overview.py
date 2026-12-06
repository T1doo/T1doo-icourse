"""screen shots -> small overview grids (4x6, 340px cells) for quick slide-title scanning. usage: overview.py lecture_dir"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
d = sys.argv[1]; fs = sorted(glob.glob(f"{d}/kept/*_screen.jpg"))
os.makedirs(f"{d}/sheets", exist_ok=True)
font = ImageFont.load_default(size=18); C, R, W = 4, 6, 340
for k in range(0, len(fs), C * R):
    g = fs[k:k + C * R]; ims = [Image.open(f) for f in g]; H = int(W * ims[0].height / ims[0].width)
    s = Image.new("RGB", (W * C, (H + 22) * R), "white"); dr = ImageDraw.Draw(s)
    for j, (f, im) in enumerate(zip(g, ims)):
        x, y = (j % C) * W, (j // C) * (H + 22)
        s.paste(im.resize((W, H), Image.LANCZOS), (x, y + 22)); dr.text((x + 4, y + 2), os.path.basename(f)[:-11], fill="red", font=font)
    s.save(f"{d}/sheets/overview_{k // (C * R):02d}.jpg", quality=85)
print(len(fs))
