#!/usr/bin/env bash
# watcher: after batch finalizes a lecture, OCR-match slides, regenerate 时间轴 with slide labels, copy to project files
W=/home/user/work; T=/home/user/tools; PF="/mnt/project-files/视频处理"
done_list=""
while true; do
  for D in $(ls $W/out); do
    [[ " $done_list " == *" $D "* ]] && continue
    [ -f "$PF/$D/时间轴.md" ] || continue
    python3 $T/match2.py $W/out/$D $W/ptext > $W/out/$D/match.log 2>&1
    python3 $T/finalize.py $W/out/$D $D >> $W/out/$D/match.log 2>&1
    cp $W/out/$D/时间轴.md $W/out/$D/transcript.txt $W/out/$D/slide_match.tsv $W/out/$D/ocr.json $W/out/$D/课件页时间表.md "$PF/$D/"
    cp $W/out/$D/sheets/overview_* "$PF/$D/sheets/"
    echo "$(date +%H:%M:%S) post $D done"; done_list="$done_list $D"
  done
  grep -q ALLDONE $W/batch.log && [ $(ls $W/out | wc -l) -le $(echo $done_list | wc -w) ] && break
  sleep 60
done
echo POSTALLDONE
