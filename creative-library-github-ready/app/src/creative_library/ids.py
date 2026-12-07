from __future__ import annotations

import re
import secrets
from datetime import datetime
from typing import Callable

INVALID_FILENAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

def now_stamp(now: datetime | None = None) -> str:
    current = now or datetime.now().astimezone()
    return current.strftime("%Y%m%d")

def now_iso(now: datetime | None = None) -> str:
    current = now or datetime.now().astimezone()
    return current.isoformat(timespec="seconds")

def new_id(prefix: str, now: datetime | None = None, randbelow: Callable[[int], int] = secrets.randbelow) -> str:
    suffix = randbelow(1_000_000)
    return f"{prefix}-{now_stamp(now)}-{suffix:06d}"

def deterministic_id(prefix: str, seed: str, now: datetime | None = None) -> str:
    value = sum((index + 1) * ord(char) for index, char in enumerate(seed)) % 1_000_000
    return f"{prefix}-{now_stamp(now)}-{value:06d}"

def safe_filename(value: str, fallback: str = "未命名", limit: int = 80) -> str:
    cleaned = INVALID_FILENAME.sub(" ", value)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().strip(".")
    if not cleaned:
        cleaned = fallback
    return cleaned[:limit].rstrip(" .") or fallback
