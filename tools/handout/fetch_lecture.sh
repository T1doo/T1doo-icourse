#!/usr/bin/env bash
# 下载并合并一节课的回放。
# 用法: fetch_lecture.sh <release_tag> <讲次文件名或日期前缀> <输出目录>
# 例:   fetch_lecture.sh prob-stat-39125 2026-12-04 /home/user/work/video
# 需要: gh 已登录且能读 T1doo/T1doo-icourse（私有仓库）。
set -euo pipefail
TAG=$1; KEY=$2; OUT=$3
REPO=${REPO:-T1doo/T1doo-icourse}
mkdir -p "$OUT"
# 找出匹配的分片（按名字排序，保证 part00 在前）
mapfile -t ROWS < <(gh api "repos/$REPO/releases/tags/$TAG" \
  --jq ".assets[] | select(.name|startswith(\"$KEY\")) | select(.name|test(\"\\\\.mp4(\\\\.part[0-9]+)?$\")) | \"\(.name) \(.id)\"" | sort)
[ ${#ROWS[@]} -gt 0 ] || { echo "没有找到 $KEY" >&2; exit 1; }
FILE=$(echo "${ROWS[0]}" | cut -d' ' -f1 | sed -E 's/\.part[0-9]+$//')
PARTS=()
for row in "${ROWS[@]}"; do
  name=${row% *}; id=${row#* }
  for i in 1 2 3 4; do
    gh api -H "Accept: application/octet-stream" "repos/$REPO/releases/assets/$id" > "$OUT/$name" && break
    echo "重试 $name ($i)" >&2; sleep $((i*5))
  done
  PARTS+=("$OUT/$name")
done
if [ ${#PARTS[@]} -gt 1 ] || [[ "${PARTS[0]}" == *.part* ]]; then
  cat "${PARTS[@]}" > "$OUT/$FILE" && rm -f "${PARTS[@]}"
fi
echo "$OUT/$FILE"
