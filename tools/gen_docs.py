# Regenerate docs/<tag>.md tables from release assets.
# usage: python3 tools/gen_docs.py docs 1073741824 YYYY-MM-DD <tag>...
import json, re, subprocess, sys, datetime, collections
R="T1doo/T1doo-icourse"
WD="一二三四五六日"
def assets(tag):
    out=subprocess.run(["gh","api",f"repos/{R}/releases/tags/{tag}"],capture_output=True,text=True,check=True).stdout
    return json.loads(out)["assets"]
def gen(path, tag, unit, today):
    txt=open(path,encoding="utf-8").read()
    head,_,rest=txt.partition("| # |")
    lec=collections.OrderedDict()
    for a in sorted(assets(tag),key=lambda a:a["name"]):
        m=re.match(r"(\d{4}-\d\d-\d\d)_s(\d+)-(\d+)\.mp4(\.part\d+)?$",a["name"])
        if not m: continue
        if a["name"].endswith(".mp4") and a["size"] < (200<<20): continue
        k=a["name"].split(".mp4")[0]
        lec.setdefault(k,{"m":m,"size":0,"parts":[]})
        lec[k]["size"]+=a["size"]; lec[k]["parts"].append(a["name"])
    rows=[]; tot=0
    for i,(k,v) in enumerate(lec.items(),1):
        m=v["m"]; d=datetime.date.fromisoformat(m[1]); tot+=v["size"]
        base=f"https://github.com/{R}/releases/download/{tag}/"
        if len(v["parts"])==1 and not v["parts"][0].endswith(tuple("0123456789")):
            links=f"[mp4]({base}{v['parts'][0]})"
        else:
            links=" · ".join(f"[{p.rsplit('.',1)[1]}]({base}{p})" for p in v["parts"])
        rows.append(f"| {i} | {m[1]} | 周{WD[d.weekday()]} | 第{int(m[2])}-{int(m[3])}节 | {v['size']/unit:.1f} GB | {links} |")
    head=re.sub(r"已下载 \d+ 节，共 [\d.]+ GB（截至 [\d-]+）",f"已下载 {len(lec)} 节，共 {tot/unit:.1f} GB（截至 {today}）",head)
    tail="\n课程还未结课，新讲次需要再运行一次下载后才会出现在这里。\n"
    open(path,"w",encoding="utf-8").write(head+"| # | 日期 | 星期 | 节次 | 大小 | 下载 |\n|---|---|---|---|---|---|\n"+"\n".join(rows)+"\n"+tail)
    return len(lec), tot/unit
if __name__=="__main__":
    d=sys.argv[1]; unit=float(sys.argv[2]); today=sys.argv[3]
    for tag in sys.argv[4:]:
        print(tag, gen(f"{d}/{tag}.md", tag, unit, today))
