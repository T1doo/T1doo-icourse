"""transcript.jsonl + kept/ -> transcript.txt (per-minute) and 时间轴.md (transcript with screenshot markers inline)
usage: finalize.py lecture_dir date"""
import json, sys, os, re
d, date = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(f"{d}/transcript.jsonl")]
# drop exact consecutive repeats (whisper loops)
clean = []
BAD = re.compile(r"不吝点赞|订阅|转发|打赏|明镜|字幕|感谢观看|谢谢观看|Amara|中文字幕")
for r in rows:
    if BAD.search(r["t"]): continue
    if clean and r["t"] == clean[-1]["t"]: continue
    clean.append(r)
def hm(s): s = int(s); return f"{s//3600}:{s%3600//60:02d}"
def hms(s): s = int(s); return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}"
out, cur, buf = [], None, []
for r in clean:
    m = int(r["s"] // 60)
    if m != cur:
        if buf: out.append(f"[{hm(cur*60)}] " + " ".join(buf))
        cur, buf = m, []
    buf.append(r["t"])
if buf: out.append(f"[{hm(cur*60)}] " + " ".join(buf))
open(f"{d}/transcript.txt", "w").write("\n".join(out) + "\n")
shots = []
for f in sorted(os.listdir(f"{d}/kept")):
    m = re.match(r"(\d+)h(\d+)m(\d+)s_(\w+)\.jpg", f)
    if m: shots.append((int(m[1])*3600 + int(m[2])*60 + int(m[3]), m[4], f))
shots.sort()
lab = {}
if os.path.exists(f"{d}/slide_match.tsv"):
    for line in open(f"{d}/slide_match.tsv").read().splitlines()[1:]:
        x = line.split("\t")
        if x[1] == "X": lab[x[0]] = " 〔课件外的页〕"
        elif x[1]: lab[x[0]] = f" 〔课件 Ch{x[1]} p{x[2]}{'?' if float(x[3]) < 0.45 else ''}〕"
L = [f"# {date} 操作系统回放：转写 + 截图时间轴", "",
     "每段前 [h:mm:ss] 是视频时间；📷 行是该时刻保存的截图（kept/ 目录，screen=右侧投影 PPT，board=中间小黑板）。",
     "转写为机器识别，同音错字多（如 超过系统→操作系统、系统交用→系统调用），以 PPT/课本为准。", ""]
i = 0; para, pstart = [], None
def flush():
    global para, pstart
    if para: L.append(f"[{hms(pstart)}] " + "".join(x if x.endswith(("。","？","！","?","!",",","，")) else x + " " for x in para).strip()); L.append("")
    para, pstart = [], None
for r in clean:
    while i < len(shots) and shots[i][0] <= r["s"]:
        flush(); L.append(f"📷 {hms(shots[i][0])} {shots[i][1]} → kept/{shots[i][2]}{lab.get(shots[i][2], '')}"); L.append(""); i += 1
    if pstart is None: pstart = r["s"]
    para.append(r["t"])
    if r["s"] - pstart > 90: flush()
flush()
while i < len(shots):
    L.append(f"📷 {hms(shots[i][0])} {shots[i][1]} → kept/{shots[i][2]}"); i += 1
open(f"{d}/时间轴.md", "w").write("\n".join(L) + "\n")
import subprocess; subprocess.run(["python3", os.path.join(os.path.dirname(__file__), "overview.py"), d])
print(len(clean), "segments,", len(shots), "shots")
