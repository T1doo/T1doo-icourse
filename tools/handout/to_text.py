"""把 transcript.jsonl 合并成按分钟分段的文本，每段前面标 [h:mm]，便于通读和引用时间戳。
用法: python3 to_text.py transcript.jsonl transcript.txt
"""
import json, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
out, cur, buf = [], None, []
for r in rows:
    m = int(r["s"] // 60)
    if m != cur:
        if buf: out.append(f"[{cur//60}:{cur%60:02d}] " + " ".join(buf))
        cur, buf = m, []
    buf.append(r["t"])
if buf: out.append(f"[{cur//60}:{cur%60:02d}] " + " ".join(buf))
open(sys.argv[2], "w").write("\n".join(out) + "\n")
