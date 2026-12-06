"""Collect transcript passages where the teacher mentions exams. usage: exam.py out_root out.md date..."""
import sys, json, re
root, outp, dates = sys.argv[1], sys.argv[2], sys.argv[3:]
KW = re.compile(r"重点|一定要|考试|期末|会考|要考|考点|考题|考的|不考|必考|常考|期中|试卷|题型|选择题|判断题|大题")
def hms(s): s = int(s); return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}"
L = ["# 老师提到考试和重点的片段（转写原文，自动摘取）", "",
     "按讲次列出转写稿里出现“重点、一定要、考试、期末、会考、要考、考点、考题、不考、必考、试卷、题型”等词的位置，前后各带一句上下文。机器转写有同音错字，务必回看对应时间的视频或截图核实。各章笔记标“老师强调/考点”时可以从这里找线索。", ""]
for i, d in enumerate(dates, 1):
    rows = [json.loads(l) for l in open(f"{root}/{d}/transcript.jsonl")]
    hits = [j for j, r in enumerate(rows) if KW.search(r["t"])]
    L.append(f"## 第{i}节 {d}（{len(hits)} 处）"); L.append("")
    last = -10
    for j in hits:
        if j - last <= 2: continue
        ctx = " ".join(rows[k]["t"] for k in range(max(0, j - 1), min(len(rows), j + 3)))
        L.append(f"- [{hms(rows[j]['s'])}] {ctx}"); last = j
    L.append("")
open(outp, "w").write("\n".join(L) + "\n")
