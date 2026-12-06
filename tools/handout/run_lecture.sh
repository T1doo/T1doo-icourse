#!/usr/bin/env bash
# 一节课全流程：下载 → 抽音频 → 转写 → 截帧去重 → 删视频。
# 用法: run_lecture.sh <release_tag> <日期前缀> <输出根目录> <probstat|linalg-zhang|linalg-kan|os|network|toc> ["课程提示词"]
# 例:   run_lecture.sh prob-stat-39125 2026-12-04 /mnt/project-files/prob-stat board "以下是复旦大学概率论与数理统计课程的课堂录音，使用简体中文。"
# 产物: <输出根目录>/<日期前缀>/{transcript.jsonl,transcript.txt,kept/,sheets/}
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
TAG=$1; KEY=$2; ROOT=$3; MODE=$4
PROMPT=${5:-以下是复旦大学课程的课堂录音，使用简体中文。}
WORK=${WORK:-/home/user/work/$KEY}
OUT=$ROOT/$KEY
mkdir -p "$WORK" "$OUT"
VIDEO=$("$HERE/fetch_lecture.sh" "$TAG" "$KEY" "$WORK")
ffmpeg -v error -y -i "$VIDEO" -vn -ac 1 -ar 16000 "$WORK/audio.wav"
python3 "$HERE/transcribe.py" "$WORK/audio.wav" "$WORK/transcript.jsonl" --prompt "$PROMPT"
python3 "$HERE/to_text.py" "$WORK/transcript.jsonl" "$WORK/transcript.txt"
python3 "$HERE/frames.py" "$VIDEO" "$WORK/frames" --preset "$MODE"
cp "$WORK/transcript.jsonl" "$WORK/transcript.txt" "$OUT/"
cp -r "$WORK/frames/kept" "$WORK/frames/sheets" "$OUT/"
rm -rf "$WORK"   # 视频和音频用完即删，磁盘只有约 60GB
echo "done -> $OUT"
