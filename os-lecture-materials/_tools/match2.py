"""OCR each kept/*_screen.jpg and match to slide deck pages by character 3-gram containment.
usage: match2.py lecture_dir ptext_dir  -> lecture_dir/ocr.json, slide_match.tsv, 课件页时间表.md"""
import sys, glob, os, re, json
d, tdir = sys.argv[1], sys.argv[2]
DECK = {1: "Chapter 1 Computer System Review", 2: "Chapter 2 Operating System Overview", 3: "Chapter 3 Processes",
        4: "Chapter 4 Threads", 5: "Chapter 5 Mutual Exclusion and Synchronization", 6: "Chapter 6 Deadlocks",
        7: "Chapter 7 Simple Memory Management", 8: "Chapter 8 Virtual Memory", 9: "Chapter 9 Uniprocessor Scheduling"}
norm = lambda s: re.sub(r"[^0-9a-z一-鿿]", "", s.lower())
def grams(s, n=3): return {s[i:i + n] for i in range(len(s) - n + 1)}
pages = {}
for f in sorted(glob.glob(f"{tdir}/c*-*.txt")):
    c, p = map(int, re.match(r"c(\d+)-(\d+)", os.path.basename(f)).groups())
    pages[(c, p)] = grams(norm(open(f, errors="ignore").read()))
cache = f"{d}/ocr.json"
ocr = json.load(open(cache)) if os.path.exists(cache) else {}
shots = sorted(glob.glob(f"{d}/kept/*_screen.jpg"))
todo = [f for f in shots if os.path.basename(f) not in ocr]
if todo:
    from rapidocr_onnxruntime import RapidOCR
    eng = RapidOCR()
    for f in todo:
        r, _ = eng(f); ocr[os.path.basename(f)] = [x[1] for x in (r or [])]
    json.dump(ocr, open(cache, "w"), ensure_ascii=False, indent=0)
def secs(name):
    h, m, s = map(int, re.match(r"(\d+)h(\d+)m(\d+)s", name).groups()); return h * 3600 + m * 60 + s
res = []
G = {}
for f in shots:
    b = os.path.basename(f); g = grams(norm(" ".join(ocr[b]))); G[b] = g
    if len(g) < 15: res.append([b, None, 0, 0]); continue
    sc = sorted(((len(g & pg) / len(g), k) for k, pg in pages.items() if pg), reverse=True)
    (s1, k1), (s2, _) = sc[0], sc[1]
    res.append([b, k1 if s1 >= 0.45 else None, s1, s1 - s2])
# slides whose OCR title is absent from the matched page text -> not in the uploaded decks (teacher's extra slides)
PT = {}
for f in glob.glob(f"{tdir}/c*-*.txt"):
    c, p = map(int, re.match(r"c(\d+)-(\d+)", os.path.basename(f)).groups()); PT[(c, p)] = norm(open(f, errors="ignore").read())
alltext = "".join(PT.values())
for r in res:
    t = norm((ocr[r[0]] or [""])[0])
    if len(t) >= 6 and (not r[1] or t[:12] not in PT[r[1][:2]]):
        cands = [k for k, v in PT.items() if t[:12] in v]
        if cands and len(G[r[0]]) >= 15:
            sc, k = max((len(G[r[0]] & pages[k]) / len(G[r[0]]), k) for k in cands)
            r[1] = k if sc >= 0.45 else (k[0], k[1], "?"); r[2] = sc; continue
    if r[1] and r[2] < 0.8 and len(t) >= 6 and t not in PT[r[1][:2]] and t[:10] not in alltext:
        r[1] = ("X",)
# second pass: low-confidence shots -> search only near the neighbouring confident pages (same chapter, +-3 pages)
for i, r in enumerate(res):
    if r[1] is not None or len(G[r[0]]) < 15: continue
    t = norm((ocr[r[0]] or [""])[0])
    if len(t) >= 6 and t[:10] not in alltext: r[1] = ("X",); continue
    cand = set()
    for j in list(range(i - 1, -1, -1))[:4] + list(range(i + 1, len(res)))[:4]:
        k = res[j][1]
        if k and len(k) == 2 and k[0] != "X":
            cand |= {(k[0], p) for p in range(k[1] - 3, k[1] + 4)}
    best = max(((len(G[r[0]] & pages[k]) / len(G[r[0]]), k) for k in cand if pages.get(k)), default=(0, None))
    if best[0] >= 0.2: r[1] = (best[1][0], best[1][1], "?"); r[2] = best[0]
with open(f"{d}/slide_match.tsv", "w") as o:
    o.write("shot\tchapter\tpage\tscore\tmargin\tocr_first_line\n")
    for b, k, s, m in res:
        o.write(f"{b}\t{k[0] if k else ''}\t{k[1] if k and len(k) > 1 else ''}\t{s:.2f}\t{m:.2f}\t{(ocr[b] or [''])[0]}\n")
# runs of consecutive shots on the same page -> time table
def hms(s): return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}"
runs = []
for b, k, s, m in res:
    t = secs(b)
    if runs and runs[-1]["k"] == k: runs[-1]["shots"].append(b); continue
    runs.append({"k": k, "t": t, "shots": [b], "first": (ocr[b] or ["(无文字)"])[0]})
date = os.path.basename(os.path.normpath(d))
L = [f"# {date} 课件页时间表（自动 OCR 匹配，供对齐用）", "",
     "按投影截图顺序列出：开始时间 → 课件第几章第几页（Chapter 文件页码，从 1 数）。'课件外' 表示投影上的标题在已上传的 9 个课件 PDF 里都找不到（老师额外放的页或新版课件），要直接看截图。'未匹配' 表示投影上不是课件 PDF 里的页（桌面、视频、其它材料或识别失败），看截图确认。", "",
     "| 开始 | 课件页 | 截图 | 投影首行文字 |", "|---|---|---|---|"]
for r in runs:
    k = r["k"]; lab = ("**课件外（老师额外的页）**" if k[0] == "X" else f"Ch{k[0]} p{k[1]}" + ("（不确定）" if len(k) > 2 else "")) if k else "未匹配"
    L.append(f"| {hms(r['t'])} | {lab} | {', '.join(x[:-11] for x in r['shots'])} | {r['first'][:50]} |")
seen = {}
for b, k, s, m in res:
    if k and len(k) == 2 and k[0] != "X": seen.setdefault(k[0], set()).add(k[1])
L += ["", "## 本节讲到的课件页（汇总）", ""]
for c in sorted(seen):
    ps = sorted(seen[c]); L.append(f"- {DECK[c]}：{len(ps)} 页，p{ps[0]}–p{ps[-1]}（{', '.join(map(str, ps))}）")
open(f"{d}/课件页时间表.md", "w").write("\n".join(L) + "\n")
print("\n".join(L[-(len(seen) + 1):]))
