from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

from creative_library.config import ProjectConfig
from creative_library.enrich import enrich_evidence
from creative_library.ingest import ingest_media
from creative_library.queueing import claim_next, complete_job, fail_job


def process_next(config: ProjectConfig) -> dict[str, Any] | None:
    claimed = claim_next(config)
    if claimed is None:
        return None
    job, processing_path = claimed
    metadata = job.get("metadata", {})
    source_path = Path(job["file_path"])
    try:
        record = ingest_media(
            config,
            source_path,
            title=metadata.get("title") or source_path.stem,
            user_why=metadata.get("user_why", ""),
            platform=metadata.get("platform", ""),
            creator=metadata.get("creator", ""),
            source_url=metadata.get("source_url", ""),
            segment_start=float(metadata.get("segment_start") or 0),
            segment_end=float(metadata["segment_end"]) if metadata.get("segment_end") else None,
        )
        evidence = enrich_evidence(
            config,
            record["evidence_dir"],
            run_asr=True,
            run_ocr=True,
            asr_engine="auto",
        )
        record["evidence_status"] = evidence.get("status")
        if evidence.get("media", {}).get("type") == "video":
            record["asr_status"] = evidence.get("asr_status", "completed")
        else:
            record["asr_status"] = "not_applicable"
        record["job_id"] = job["id"]
        complete_job(config, processing_path, record)
        try:
            source_path.unlink()
        except FileNotFoundError:
            pass
        return record
    except Exception as error:
        fail_job(config, processing_path, f"{type(error).__name__}: {error}")
        raise


def worker_loop(config: ProjectConfig, stop_event: threading.Event, interval: float = 2.0) -> None:
    while not stop_event.is_set():
        try:
            processed = process_next(config)
        except Exception:
            processed = None
        if processed is None:
            stop_event.wait(interval)
