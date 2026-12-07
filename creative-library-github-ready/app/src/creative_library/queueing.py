from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Any

from creative_library.config import ProjectConfig
from creative_library.ids import now_iso, now_stamp
from creative_library.jsonio import load_json, write_json


def queue_dirs(config: ProjectConfig) -> dict[str, Path]:
    base = config.data_dir / "queue"
    return {
        "pending": base / "pending",
        "processing": base / "processing",
        "done": base / "done",
        "failed": base / "failed",
    }


def ensure_queue(config: ProjectConfig) -> dict[str, Path]:
    directories = queue_dirs(config)
    for directory in directories.values():
        directory.mkdir(parents=True, exist_ok=True)
    return directories


def enqueue_upload(
    config: ProjectConfig,
    file_path: str | Path,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    directories = ensure_queue(config)
    job_id = f"JOB-{now_stamp()}-{secrets.randbelow(1_000_000):06d}"
    job = {
        "id": job_id,
        "status": "pending",
        "file_path": str(Path(file_path).resolve()),
        "metadata": metadata,
        "attempts": 0,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "error": None,
        "record": None,
    }
    write_json(directories["pending"] / f"{job_id}.json", job)
    return job


def claim_next(config: ProjectConfig) -> tuple[dict[str, Any], Path] | None:
    directories = ensure_queue(config)
    for pending in sorted(directories["pending"].glob("*.json")):
        processing = directories["processing"] / pending.name
        try:
            os.replace(pending, processing)
        except FileNotFoundError:
            continue
        job = load_json(processing)
        job["status"] = "processing"
        job["attempts"] = int(job.get("attempts", 0)) + 1
        job["updated_at"] = now_iso()
        write_json(processing, job)
        return job, processing
    return None


def complete_job(config: ProjectConfig, processing_path: str | Path, record: dict[str, Any]) -> None:
    directories = ensure_queue(config)
    source = Path(processing_path)
    job = load_json(source)
    job["status"] = "done"
    job["record"] = record
    job["updated_at"] = now_iso()
    write_json(source, job)
    os.replace(source, directories["done"] / source.name)


def fail_job(config: ProjectConfig, processing_path: str | Path, error: str) -> None:
    directories = ensure_queue(config)
    source = Path(processing_path)
    job = load_json(source)
    job["status"] = "failed"
    job["error"] = error
    job["updated_at"] = now_iso()
    write_json(source, job)
    os.replace(source, directories["failed"] / source.name)
