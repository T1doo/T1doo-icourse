# T1doo-icourse

Personal tool: download full iCourse replays of my own enrolled courses
for exam review. Login/API code adapted from
[Fudan_iCourse_Subscriber](https://github.com/T1doo/Fudan_iCourse_Subscriber).

- Secrets: `STUID` (student id), `UISPSW` (UIS password). Never commit them.
- Actions → **iCourse replays** → Run workflow:
  - `list`: searches the newest term for the six course titles and, if
    `course_ids` is given, lists every lecture. Nothing downloaded.
  - `download`: one Release per course (tag `prob-stat`, `os`, `network`,
    `linalg`, `toc`, `culture`), one asset per lecture
    `YYYY-MM-DD_sNN-NN.mp4`, plus `index.json`. Already-uploaded lectures
    are skipped, so just rerun if a job times out (6h limit).
- Files ≥ 2 GiB are split into `.partNN`; join with `cat x.part* > x.mp4`.
- Keep this repo private: the recordings are for personal study only.
- Runs can also be started by committing `jobs/request.json`
  (`{"mode": "list"|"download", "course_ids": "...", "dates": "...", "term": ""}`).
  Each run's log is saved to the `logs` release (secrets are masked).
