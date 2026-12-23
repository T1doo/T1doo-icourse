"""Download full iCourse replays of your own courses into GitHub Releases.

Modes
  list      Log in once, search this term's courses for the titles in
            COURSE_SLUGS, and (if --courses is given) list every lecture.
            Nothing is downloaded.
  download  For each course id: one Release per course (tag = slug), one
            asset per lecture (YYYY-MM-DD_sNN-NN.mp4) plus index.json.
            Lectures already uploaded are skipped, so a rerun resumes.

Credentials are read from env StuId / UISPsw (filled from repo Secrets).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time

import requests

from src.api.icourse import ICourseClient
from src.api.webvpn import WebVPNSession
from src.mp4check import assets_truncated, expected_size, file_truncated

# Chinese course title -> ASCII release tag
COURSE_SLUGS = {
    "中美文化对比研究": "culture",
    "计算理论基础": "toc",
    "概率论与数理统计": "prob-stat",
    "线性代数": "linalg",
    "计算机网络": "network",
    "操作系统": "os",
}

MAX_ASSET = 1900 * 1024 * 1024  # GitHub release assets must be < 2 GiB
SUMMARY = os.environ.get("GITHUB_STEP_SUMMARY")
MAX_LOGINS = 2  # keep logins few: too many trigger a second-factor check


_LIST_LINES: list[str] = []


def summary(line=""):
    print(line)
    _LIST_LINES.append(line)
    if SUMMARY:
        with open(SUMMARY, "a", encoding="utf-8") as f:
            f.write(line + "\n")


_logins = 0


def login() -> ICourseClient:
    global _logins
    if _logins >= MAX_LOGINS:
        sys.exit(f"[!] Already logged in {_logins} times this run; stopping "
                 "to avoid triggering a second-factor check. Rerun later.")
    _logins += 1
    try:
        for i in range(3):  # WebVPN step alone never asks for a 2nd factor
            vpn = WebVPNSession()
            vpn.on_qr = publish_qr
            try:
                vpn.login()
                break
            except Exception as e:
                print(f"[Login] WebVPN attempt {i + 1} failed: {e}")
                if i == 2:
                    raise
                time.sleep(10)
        try:
            vpn.authenticate_icourse()
        except RuntimeError as e:
            if "cold" not in str(e):
                raise
            # WebVPN cookie did not stick; redo only the WebVPN part once.
            print("[Login] WebVPN session cold, logging in to WebVPN again")
            vpn = WebVPNSession()
            vpn.on_qr = publish_qr
            vpn.login()
            vpn.authenticate_icourse()
    except Exception as e:
        sys.exit(f"[!] Login failed: {type(e).__name__}: {e}\n"
                 "    If this keeps happening, UIS may be asking for a second "
                 "factor (SMS/QR). Log in once in a browser, then retry later.")
    return ICourseClient(vpn)


def _git(*args, check=True):
    return subprocess.run(["git", *args], check=check, text=True,
                          capture_output=True)


def publish_qr(qr_text: str) -> None:
    """Push the second-factor QR text to branch `login-qr` so the operator
    can render it and show it to the account owner to scan."""
    d = "/tmp/login-qr"
    _git("init", "-q", d)
    with open(f"{d}/qr.txt", "w") as f:
        f.write(f"{qr_text}\n{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
    remote = _git("remote", "get-url", "origin").stdout.strip()
    _git("-C", d, "add", "qr.txt")
    _git("-C", d, "-c", "user.name=icourse-bot", "-c",
         "user.email=bot@users.noreply.github.com", "commit", "-qm", "login qr")
    hdr = _git("config", "--get-regexp", r"http\..*\.extraheader",
               check=False).stdout.split("\n")[0]
    extra = []
    if hdr:
        k, v = hdr.split(" ", 1)
        extra = ["-c", f"{k}={v}"]
    _git(*extra, "-C", d, "push", "-qf", remote, "HEAD:refs/heads/login-qr")
    print("[2FA] QR published to branch login-qr; waiting for scan...",
          flush=True)


def ensure_alive(client: ICourseClient) -> ICourseClient:
    if client.check_alive():
        return client
    print("[Session] expired, logging in again...")
    return login()


# ---------------------------------------------------------------- list mode

def search_courses(client: ICourseClient, term: str | None):
    """Search the given (or newest) term for each title in COURSE_SLUGS."""
    if not term:
        terms = client.discover_terms(code_min=20, code_max=40)
        if not terms:
            summary("No terms found.")
            return
        term = terms[0]["code"]
        summary(f"Newest term: {terms[0]['name']} (code {term})")
    url = f"{client.base_url}/portal/courseapi/v3/multi-search/get-course-list"
    summary("\n### Course search\n")
    summary("| 课程 | course_id | 教师 | 标题 |")
    summary("|---|---|---|---|")
    for title in COURSE_SLUGS:
        resp = client.vpn.get(url, params={
            "tenant": "222", "term": term, "page": 1, "per_page": 50,
            "title": title,
        })
        try:
            items = resp.json().get("data", {}).get("list", []) or []
        except ValueError:
            items = []
        if not items:
            summary(f"| {title} | (not found) | | |")
        for it in items:
            summary(f"| {title} | {it.get('id') or it.get('course_id')} | "
                    f"{it.get('realname', '')} | {it.get('title', '')} |")


def list_lectures(client: ICourseClient, course_ids):
    for cid in course_ids:
        client = ensure_alive(client)
        d = client.get_course_detail(cid)
        lectures = sorted(d["lectures"], key=lambda l: (l["date"], l["sub_title"]))
        pb = sum(1 for l in lectures if l["has_playback"])
        summary(f"\n### {d['title']} ({cid}) - {d['teacher']}: "
                f"{len(lectures)} lectures, {pb} with replay\n")
        for l in lectures:
            mark = "" if l["has_playback"] else "  (no replay)"
            summary(f"- {asset_name(l)}  sub_id={l['sub_id']}  "
                    f"{l['sub_title']}{mark}")
    return client


# ------------------------------------------------------------ download mode

def asset_name(lecture: dict) -> str:
    sections = ""
    m = re.search(r"第\s*(\d+)\s*(?:[-~至]\s*(\d+))?\s*节", lecture["sub_title"])
    if m:
        a = int(m.group(1))
        b = int(m.group(2) or a)
        sections = f"_s{a:02d}-{b:02d}"
    return f"{lecture['date']}{sections}.mp4"


def gh(*args, check=True, capture=False):
    return subprocess.run(["gh", *args], check=check, text=True,
                          capture_output=capture)


def ensure_release(tag: str, title: str) -> set[str]:
    r = gh("release", "view", tag, "--json", "assets", check=False, capture=True)
    if r.returncode != 0:
        gh("release", "create", tag, "--title", title,
           "--notes", f"iCourse replays: {title}")
        return set()
    names = {a["name"] for a in json.loads(r.stdout)["assets"]}
    # Lectures uploaded truncated (replay was still processing) are treated
    # as missing so they are redone; their old assets are removed first.
    for bad in truncated_lectures(tag):
        print(f"[redo] {bad}: uploaded copy is truncated")
        names.discard(bad)
        names.discard(bad + ".part00")
    return names


def lecture_assets(tag: str) -> dict[str, list[dict]]:
    """Map lecture file name -> its release assets (parts in order)."""
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    r = gh("api", f"repos/{repo}/releases/tags/{tag}", capture=True)
    groups: dict[str, list[dict]] = {}
    for a in json.loads(r.stdout)["assets"]:
        m = re.match(r"(.+\.mp4)(\.part\d+)?$", a["name"])
        if m:
            groups.setdefault(m.group(1), []).append(a)
    for g in groups.values():
        g.sort(key=lambda a: a["name"])
    return groups


def truncated_lectures(tag: str) -> list[str]:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GH_TOKEN", "")
    if not repo or not token:
        return []
    bad = []
    for name, parts in lecture_assets(tag).items():
        try:
            if (sum(p["size"] for p in parts) < MIN_LECTURE_BYTES
                    or assets_truncated(repo, parts, token)):
                bad.append(name)
        except Exception as e:  # never block a run on the check itself
            print(f"[warn] could not check {name}: {e}")
    return bad


def delete_lecture_assets(tag: str, name: str) -> None:
    for a in lecture_assets(tag).get(name, []):
        gh("release", "delete-asset", tag, a["name"], "-y", check=False)


MIN_LECTURE_BYTES = 200 << 20


def download(client: ICourseClient, url: str, path: str):
    """Download url to path, resuming with Range requests when the stream
    stops early.

    iCourse/WebVPN serves replays without Content-Length and sometimes just
    closes the connection mid-file (2026-12-22: three tries of one lecture
    ended at 28, 35 and 392 MB, while the file's own header said ~1.7 GB).
    The MP4 box headers tell how big the file should be, so we keep asking
    for the rest.
    """
    t0 = time.time()
    part = path + ".part"
    done, last, resumes = 0, 0.0, 0
    open(part, "wb").close()
    while True:
        headers = {"Range": f"bytes={done}-"} if done else {}
        resp = client.vpn.get(url, stream=True, timeout=(30, 300),
                              headers=headers)
        resp.raise_for_status()
        if done and resp.status_code != 206:
            print("    server ignored Range; starting over", flush=True)
            done = 0
            open(part, "wb").close()
        total = int(resp.headers.get("content-length", 0))
        try:
            with open(part, "ab") as f:
                for chunk in resp.iter_content(chunk_size=1 << 20):
                    f.write(chunk)
                    done += len(chunk)
                    if time.time() - last > 30:
                        last = time.time()
                        print(f"    {done >> 20} MB", flush=True)
        except requests.exceptions.RequestException as e:
            print(f"    stream error at {done >> 20} MB: {type(e).__name__}",
                  flush=True)
        want = expected_size(part)
        if want is None and not file_truncated(part) \
                and done >= MIN_LECTURE_BYTES:
            break
        resumes += 1
        if resumes > 30:
            os.remove(part)
            raise RuntimeError(f"still incomplete after {resumes} resumes "
                               f"({done >> 20} MB"
                               + (f" of {want >> 20} MB)" if want else ")"))
        print(f"    stream ended at {done >> 20} MB"
              + (f" of {want >> 20} MB" if want else "")
              + f"; resuming ({resumes})", flush=True)
        time.sleep(3)
    os.replace(part, path)
    print(f"    done: {done >> 20} MB in {time.time() - t0:.0f}s"
          + (f", {resumes} resumes" if resumes else ""))


def upload(tag: str, path: str) -> list[str]:
    """Upload file (split into parts if >= 2 GiB). Returns asset names."""
    size = os.path.getsize(path)
    if size <= MAX_ASSET:
        gh("release", "upload", tag, path, "--clobber")
        return [os.path.basename(path)]
    subprocess.run(["split", "-b", str(MAX_ASSET), "-d", "-a", "2",
                    path, path + ".part"], check=True)
    os.remove(path)
    names = []
    for p in sorted(x for x in os.listdir(os.path.dirname(path) or ".")
                    if x.startswith(os.path.basename(path) + ".part")):
        full = os.path.join(os.path.dirname(path) or ".", p)
        gh("release", "upload", tag, full, "--clobber")
        os.remove(full)
        names.append(p)
    return names


def matches_slot(lectures, slot: str) -> bool:
    """slot like "5:1-2" = Friday (ISO weekday 5), sections 1-2."""
    import datetime
    wd, secs = slot.split(":")
    for l in lectures:
        try:
            day = datetime.date.fromisoformat(l["date"]).isoweekday()
        except ValueError:
            continue
        if day == int(wd) and f"_s{int(secs.split('-')[0]):02d}-{int(secs.split('-')[1]):02d}" in asset_name(l):
            return True
    return False


def download_course(client, cid: str, dates: set[str], workdir: str,
                    slot: str = ""):
    client = ensure_alive(client)
    d = client.get_course_detail(cid)
    if slot and not matches_slot(d["lectures"], slot):
        summary(f"\n### {d['title']} ({cid}): not your slot {slot}, skipped")
        return client
    slug = next((v for k, v in COURSE_SLUGS.items()
                 if d["title"].startswith(k)), "course")
    tag = f"{slug}-{cid}"  # e.g. linalg-38200; unique even for same title
    existing = ensure_release(tag, f"{d['title']} - {d['teacher']} ({cid})")
    summary(f"\n### {d['title']} ({cid}) -> release `{tag}`\n")

    lectures = sorted((l for l in d["lectures"] if l["has_playback"]),
                      key=lambda l: (l["date"], l["sub_title"]))
    seen_names: set[str] = set()
    index = []
    for l in lectures:
        name = asset_name(l)
        if name in seen_names:  # duplicate date+sections -> add sub_id
            name = name[:-4] + f"_{l['sub_id']}.mp4"
        seen_names.add(name)
        entry = {"file": name, "sub_id": l["sub_id"], "date": l["date"],
                 "sub_title": l["sub_title"], "lecturer": l["lecturer_name"]}
        index.append(entry)
        if dates and l["date"] not in dates:
            continue
        if name in existing or (name + ".part00") in existing:
            print(f"[skip] {name} already uploaded")
            continue
        print(f"[get ] {name} ({l['sub_title']})", flush=True)
        try:
            client = ensure_alive(client)
            url = client.get_video_url(cid, l["sub_id"])
            if not url:
                summary(f"- {name}: no video URL, skipped")
                continue
            path = os.path.join(workdir, name)
            for attempt in range(3):
                try:
                    download(client, url, path)
                    break
                except Exception as e:
                    print(f"    attempt {attempt + 1} failed: {e}")
                    if attempt == 2:
                        raise
                    time.sleep(10)
                    client = ensure_alive(client)
                    url = client.get_video_url(cid, l["sub_id"])
            delete_lecture_assets(tag, name)
            entry["assets"] = upload(tag, path)
            summary(f"- {name}: uploaded")
        except SystemExit:
            raise
        except Exception as e:
            summary(f"- {name}: FAILED ({type(e).__name__}: {e})")
        finally:
            for p in (os.path.join(workdir, name),
                      os.path.join(workdir, name + ".part")):
                if os.path.exists(p):
                    os.remove(p)

    idx_path = os.path.join(workdir, "index.json")
    with open(idx_path, "w", encoding="utf-8") as f:
        json.dump({"course_id": cid, "title": d["title"],
                   "teacher": d["teacher"], "lectures": index},
                  f, ensure_ascii=False, indent=2)
    gh("release", "upload", tag, idx_path, "--clobber")
    os.remove(idx_path)
    return client


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["list", "download"], default="list")
    ap.add_argument("--courses", default="",
                    help="comma/space separated course ids")
    ap.add_argument("--dates", default="",
                    help="optional YYYY-MM-DD list; empty = all lectures")
    ap.add_argument("--term", default="", help="term code for list search")
    ap.add_argument("--workdir", default="videos")
    a = ap.parse_args()

    course_ids = [c for c in re.split(r"[,\s]+", a.courses) if c]
    dates = {x for x in re.split(r"[,\s]+", a.dates) if x}
    os.makedirs(a.workdir, exist_ok=True)

    client = login()
    info = client.get_userinfo()
    print(f"[*] Logged in (user id {info.get('id')})")

    if a.mode == "list":
        search_courses(client, a.term or None)
        if course_ids:
            list_lectures(client, course_ids)
        # Save the listing as a release asset so it can be read later.
        out = os.path.join(a.workdir, "list.md")
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n".join(_LIST_LINES) + "\n")
        ensure_release("list", "Course / lecture listing")
        gh("release", "upload", "list", out, "--clobber")
        return

    if not course_ids:
        sys.exit("download mode needs --courses")
    for spec in course_ids:
        cid, _, slot = spec.partition("@")  # e.g. 40445@5:1-2
        client = download_course(client, cid, dates, a.workdir, slot)


if __name__ == "__main__":
    main()
