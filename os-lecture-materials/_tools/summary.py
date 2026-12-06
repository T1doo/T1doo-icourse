"""Build per-lecture chapter segments from slide_match.tsv. usage: summary.py out_root date..."""
import sys, re, os
root = sys.argv[1]; dates = sys.argv[2:]
def secs(n):
    h, m, s = map(int, re.match(r"(\d+)h(\d+)m(\d+)s", n).groups()); return h*3600+m*60+s
def hm(s): return f"{s//3600}:{s%3600//60:02d}"
for i, d in enumerate(dates, 1):
    rows = [l.split("\t") for l in open(f"{root}/{d}/slide_match.tsv").read().splitlines()[1:]]
    pts = [(secs(r[0]), int(r[1]), int(r[2])) for r in rows if r[1] and r[1] != "X" and float(r[3]) >= 0.45]
    xs = [(secs(r[0]), r[5]) for r in rows if r[1] == "X"]
    # contiguous chapter blocks (ignore single-shot jumps)
    blocks = []
    for t, c, p in pts:
        if blocks and blocks[-1][0] == c: blocks[-1][2] = t; blocks[-1][3].append(p)
        else: blocks.append([c, t, t, [p]])
    out = []
    for c, t0, t1, ps in blocks:
        if len(ps) < 3: out.append(f"  ({hm(t0)} 跳到 Ch{c} p{','.join(map(str, sorted(set(ps))))})"); continue
        out.append(f"  {hm(t0)}–{hm(t1)}  Ch{c} p{min(ps)}–p{max(ps)}  （{len(set(ps))} 页）")
    print(f"第{i}节 {d}"); print("\n".join(out))
    if xs: print("  课件外的页：" + "；".join(f"{hm(t)} {x}" for t, x in xs))
