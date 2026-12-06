# 课程回放 → 讲义素材 工具

在 Claude 云环境（4 核 CPU、15GB 内存、约 60GB 磁盘、无 GPU）里实测可用。详细说明见项目文件里的交接文档 `handoff/prob-stat-pipeline.md`。

```bash
pip install faster-whisper soundfile pillow numpy
# 一节课（板书课）
tools/handout/run_lecture.sh prob-stat-39125 2026-12-04 /home/user/out board "以下是复旦大学概率论与数理统计课程的课堂录音，使用简体中文。"
```

| 脚本 | 作用 |
|---|---|
| `fetch_lecture.sh` | 从 Release 下载一节课所有分片并合并成 mp4 |
| `transcribe.py` | faster-whisper large-v3-turbo，CPU int8，输出带时间戳的 jsonl |
| `to_text.py` | jsonl → 按分钟分段、带 `[h:mm]` 的纯文本 |
| `frames.py` | 截帧去重：`board`（板书，原分辨率每 20 秒）或 `slides`（投影，关键帧） + 拼版 |
| `run_lecture.sh` | 串起以上步骤，结束后删除视频和音频 |
