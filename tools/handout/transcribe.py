"""语音转文字（faster-whisper，CPU）。
用法: python3 transcribe.py <audio.wav 16kHz 单声道> <out.jsonl> [--model turbo|small] [--prompt "课程提示词"]
输出每行一个 JSON: {"s": 开始秒, "e": 结束秒, "t": 文本}，边转边写，可随时查看进度。
"""
import argparse, json, time
import soundfile as sf
from faster_whisper import WhisperModel

MODELS = {"turbo": "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
          "small": "Systran/faster-whisper-small"}
ap = argparse.ArgumentParser()
ap.add_argument("audio"); ap.add_argument("out")
ap.add_argument("--model", default="turbo")
ap.add_argument("--prompt", default="以下是复旦大学课程的课堂录音，使用简体中文。")
a = ap.parse_args()
t0 = time.time()
model = WhisperModel(MODELS.get(a.model, a.model), device="cpu", compute_type="int8", cpu_threads=4)
# 用 soundfile 读音频：环境里的 PyAV 版本与 faster-whisper 自带的 decode_audio 不兼容
audio, sr = sf.read(a.audio, dtype="float32")
assert sr == 16000, "请先用 ffmpeg 转成 16kHz 单声道"
segs, _ = model.transcribe(audio, language="zh", vad_filter=True, beam_size=1,
                           condition_on_previous_text=False, initial_prompt=a.prompt)
with open(a.out, "w") as o:
    for s in segs:
        o.write(json.dumps({"s": round(s.start, 1), "e": round(s.end, 1), "t": s.text.strip()}, ensure_ascii=False) + "\n")
        o.flush()
print(f"DONE {time.time()-t0:.0f}s, audio {len(audio)/16000:.0f}s")
