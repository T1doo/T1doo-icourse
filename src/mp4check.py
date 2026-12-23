"""Detect truncated MP4 files by walking the top-level boxes.

iCourse sometimes serves a replay that is still being processed as a stream
that stops early (no content-length, so the download looks fine). The moov
box at the start still describes the whole lecture, so the mdat box header
claims more bytes than the file has. A complete file's top-level boxes end
exactly at EOF.
"""
import os
import struct
from typing import Callable

import requests


def truncated(read_at: Callable[[int, int], bytes], total: int) -> bool:
    off = 0
    while off < total:
        hdr = read_at(off, 16)
        if len(hdr) < 8:
            return True
        size = struct.unpack(">I", hdr[:4])[0]
        if size == 1:
            if len(hdr) < 16:
                return True
            size = struct.unpack(">Q", hdr[8:16])[0]
        elif size == 0:  # box runs to EOF
            return False
        if size < 8:
            return False  # not something we understand; don't flag it
        if off + size > total:
            return True
        off += size
    return False


def expected_size(path: str) -> int | None:
    """Total size the file's own box headers promise, if it is truncated.

    Returns None if the file is complete or the size cannot be told yet
    (e.g. not even the moov box has arrived).
    """
    total = os.path.getsize(path)
    with open(path, "rb") as f:
        off = 0
        while off < total:
            f.seek(off)
            hdr = f.read(16)
            if len(hdr) < 16:
                return None
            size = struct.unpack(">I", hdr[:4])[0]
            if size == 1:
                size = struct.unpack(">Q", hdr[8:16])[0]
            elif size == 0 or size < 8:
                return None
            if off + size > total:
                return off + size if hdr[4:8] == b"mdat" else None
            off += size
    return None


def file_truncated(path: str) -> bool:
    total = os.path.getsize(path)
    with open(path, "rb") as f:
        def read_at(off, n):
            f.seek(off)
            return f.read(n)
        return truncated(read_at, total)


def assets_truncated(repo: str, parts: list[dict], token: str) -> bool:
    """parts: release assets (id, size) in order, together forming one mp4."""
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {token}"
    locs: dict[int, str] = {}

    def location(aid):
        if aid not in locs:
            r = s.get(f"https://api.github.com/repos/{repo}/releases/assets/{aid}",
                      headers={"Accept": "application/octet-stream"},
                      allow_redirects=False, timeout=30)
            locs[aid] = r.headers.get("Location") or r.url
        return locs[aid]

    def read_at(off, n):
        base = 0
        for p in parts:
            if off < base + p["size"]:
                rel = off - base
                end = min(rel + n, p["size"]) - 1
                r = requests.get(location(p["id"]), timeout=30,
                                 headers={"Range": f"bytes={rel}-{end}"})
                data = r.content[: end - rel + 1]
                if len(data) < n and end == p["size"] - 1:
                    data += read_at(base + p["size"], n - len(data)) \
                        if base + p["size"] < sum(q["size"] for q in parts) else b""
                return data
            base += p["size"]
        return b""

    return truncated(read_at, sum(p["size"] for p in parts))
