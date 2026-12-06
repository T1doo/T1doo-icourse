#!/usr/bin/env bash
# usage: batch.sh WAITPID date1 date2 ...   (runs in /home/user/work)
set -uo pipefail
W=/home/user/work; T=/home/user/tools; PF="/mnt/project-files/视频处理"
REPO=T1doo/T1doo-icourse; TAG=os-40297
log(){ echo "$(date +%H:%M:%S) $*"; }
prep(){ # date -> W/v/<date>.mp4, segments in project files, W/a_<date>.wav
  local D=$1 name ids
  mkdir -p $W/v
  mapfile -t ids < <(gh api repos/$REPO/releases/tags/$TAG --jq ".assets[]|select(.name|startswith(\"$D\"))|select(.name|test(\"part\"))|\"\(.name) \(.id)\"" | sort | awk '{print $2}')
  rm -f $W/v/$D.mp4
  for id in "${ids[@]}"; do
    for i in 1 2 3 4 5; do gh api -H "Accept: application/octet-stream" repos/$REPO/releases/assets/$id > $W/v/p_$id && break; log "retry $id"; sleep $((i*10)); done
    cat $W/v/p_$id >> $W/v/$D.mp4; rm -f $W/v/p_$id
  done
  log "$D downloaded $(stat -c %s $W/v/$D.mp4)"
  rm -rf $W/seg && mkdir -p $W/seg
  ffmpeg -v error -i $W/v/$D.mp4 -c copy -map 0 -f segment -segment_time 1200 -reset_timestamps 1 -segment_start_number 1 "$W/seg/${D}_s06-08_p%02d.mp4"
  for f in $W/seg/*.mp4; do
    for i in 1 2 3; do cp "$f" "$PF/视频/" && [ "$(stat -c %s "$f")" = "$(stat -c %s "$PF/视频/$(basename $f)")" ] && break; log "cp retry $f"; sleep 10; done
  done
  rm -rf $W/seg
  ffmpeg -v error -y -i $W/v/$D.mp4 -vn -ac 1 -ar 16000 $W/a_$D.wav
  log "$D prepped"
}
finalize(){ local D=$1
  python3 $T/finalize.py $W/out/$D $D
  mkdir -p "$PF/$D"; cp $W/out/$D/transcript.jsonl $W/out/$D/transcript.txt $W/out/$D/时间轴.md $W/out/$D/plan.json "$PF/$D/"
  cp -r $W/out/$D/kept $W/out/$D/sheets "$PF/$D/"
  log "$D finalized: $(ls "$PF/$D/kept" | wc -l) shots"; rm -f $W/a_$D.wav
}
PREVPID=$1; shift; PREV=${FIRSTPREV:-}
for D in "$@"; do
  prep $D
  while kill -0 $PREVPID 2>/dev/null; do sleep 20; done
  [ -n "$PREV" ] && finalize $PREV
  mkdir -p $W/out/$D
  python3 $T/transcribe.py $W/a_$D.wav $W/out/$D/transcript.jsonl > $W/out/$D/tr.log 2>&1 &
  PREVPID=$!; PREV=$D; log "$D transcribing pid $PREVPID"
  python3 $T/frames2.py $W/v/$D.mp4 $W/out/$D > $W/out/$D/fr.log 2>&1; log "$D frames: $(tail -3 $W/out/$D/fr.log | tr '\n' ' ')"
  rm -f $W/v/$D.mp4
done
while kill -0 $PREVPID 2>/dev/null; do sleep 20; done
[ -n "$PREV" ] && finalize $PREV
log ALLDONE
