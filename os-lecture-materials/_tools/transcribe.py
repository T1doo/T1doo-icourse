"""faster-whisper CPU transcription. usage: transcribe.py audio.wav out.jsonl [--start S --dur D] [--hot]"""
import argparse, json, time
import soundfile as sf
from faster_whisper import WhisperModel
PROMPT = ("以下是复旦大学操作系统课程（谢志鹏老师）的课堂录音，使用简体中文，夹杂英文术语。"
          "术语：操作系统 operating system、进程 process、线程 thread、内核 kernel、系统调用 system call、中断 interrupt、"
          "处理器 processor、寄存器 register、高速缓存 cache、主存 main memory、辅存、内存、磁盘 disk、"
          "互斥 mutual exclusion、临界区 critical section、信号量 semaphore、管程 monitor、死锁 deadlock、饥饿 starvation、"
          "分页 paging、分段 segmentation、页表 page table、缺页 page fault、虚拟内存 virtual memory、驻留集 resident set、"
          "工作集 working set、调度 scheduling、时间片 time slice、上下文切换 context switch。")
HOT = ("进程 线程 内核 系统调用 中断 寄存器 高速缓存 主存 辅存 临界区 信号量 管程 死锁 页表 缺页 虚拟内存 驻留集 工作集 调度 "
       "process thread kernel interrupt cache semaphore mutex deadlock page table page fault TLB")
ap = argparse.ArgumentParser()
ap.add_argument("audio"); ap.add_argument("out")
ap.add_argument("--start", type=float, default=0); ap.add_argument("--dur", type=float, default=0)
ap.add_argument("--hot", action="store_true")
a = ap.parse_args()
t0 = time.time()
model = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=4)
audio, sr = sf.read(a.audio, dtype="float32"); assert sr == 16000
s0 = int(a.start * sr); audio = audio[s0: s0 + int(a.dur * sr)] if a.dur else audio[s0:]
segs, _ = model.transcribe(audio, language="zh", vad_filter=True, beam_size=1, condition_on_previous_text=False,
                           initial_prompt=PROMPT, hotwords=HOT if a.hot else None)
with open(a.out, "w") as o:
    for s in segs:
        o.write(json.dumps({"s": round(s.start + a.start, 1), "e": round(s.end + a.start, 1), "t": s.text.strip()}, ensure_ascii=False) + "\n"); o.flush()
print(f"DONE {time.time()-t0:.0f}s, audio {len(audio)/16000:.0f}s")
