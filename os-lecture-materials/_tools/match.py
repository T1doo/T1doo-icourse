"""Match each kept/*_screen.jpg to a slide page (chapter, page). usage: match.py lecture_dir pages_dir -> lecture_dir/slide_match.tsv"""
import sys, glob, os, re
import numpy as np, cv2
d, pdir = sys.argv[1], sys.argv[2]
W, H = 120, 85
def feat(g):
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
    g = g - cv2.GaussianBlur(g, (0, 0), 6)          # high-pass: keep text/lines, drop gradients
    g = np.abs(g); g = cv2.GaussianBlur(g, (0, 0), 1.2)
    g -= g.mean(); n = np.linalg.norm(g); return (g / n).ravel() if n else g.ravel()
pages = sorted(glob.glob(f"{pdir}/c*-*.png"))
keys = [tuple(map(int, re.match(r"c(\d+)-(\d+)", os.path.basename(p)).groups())) for p in pages]
P = np.stack([feat(cv2.imread(p, cv2.IMREAD_GRAYSCALE)) for p in pages])
rows = []
for f in sorted(glob.glob(f"{d}/kept/*_screen.jpg")):
    g = cv2.imread(f, cv2.IMREAD_GRAYSCALE)[8:388, 95:600]
    g = 255 - cv2.equalizeHist(255 - g) if False else g
    sc = P @ feat(g); o = np.argsort(-sc)
    b, b2 = o[0], o[1]
    rows.append((os.path.basename(f)[:-11], keys[b][0], keys[b][1], sc[b], sc[b] - sc[b2], keys[b2]))
with open(f"{d}/slide_match.tsv", "w") as out:
    out.write("time\tchapter\tpage\tscore\tmargin\n")
    for t, c, p, s, m, k2 in rows: out.write(f"{t}\t{c}\t{p}\t{s:.3f}\t{m:.3f}\n")
for r in rows: print(r[0], f"Ch{r[1]} p{r[2]}", f"{r[3]:.2f} +{r[4]:.2f}", "2nd", r[5])
