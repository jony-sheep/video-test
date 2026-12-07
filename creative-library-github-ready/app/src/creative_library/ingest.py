from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from creative_library.config import ProjectConfig
from creative_library.ids import new_id, now_iso, safe_filename
from creative_library.jsonio import write_json, write_text
from creative_library.media import ffprobe_metadata, media_type, extract_visual_evidence
from creative_library.trea import prepare_trae_request

def _copy_and_hash(source: Path, destination: Path) -> str:
    digest = hashlib.sha256()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as reader, destination.open("wb") as writer:
        while chunk := reader.read(1024 * 1024):
            digest.update(chunk)
            writer.write(chunk)
    shutil.copystat(source, destination)
    return digest.hexdigest()

def _quote(value: Any) -> str:
    return json.dumps("" if value is None else str(value), ensure_ascii=False)

def _render_source_card(record: dict[str, Any]) -> str:
    return f"""---
id: {record['source_id']}
type: source
schema_version: "1.0"
status: draft
title: {_quote(record["title"])}
platform: {_quote(record["platform"])}
source_url: {_quote(record["source_url"])}
creator: {_quote(record["creator"])}
published_at: ""
captured_at: "{record['received_at']}"
uploader: "local"
rights_status: reference_only
media_uri: {_quote(record["media_relative"])}
local_cache_uri: {_quote(record["stored_media"])}
file_hash: "{record['file_hash']}"
duration_seconds: {record['duration_seconds'] or 0}
tags: []
related_material_ids: []
---

# {record['title']}

## 来源说明

本地采集的 {record['media_type']} 素材，等待进一步的视觉和结构拆解。

## 采集备注

{record['user_why']}

## 可用性与限制

- 原链接：{record['source_url'] or '未提供'}
- 保存日期：{record['received_at']}
- 使用限制：默认仅作参考，未确认商用权利。

## 素材片段

- 素材 ID：[[{record["material_id"]}]]
- 分析状态：等待 Trae 或视觉模型分析
- 证据包：{record['evidence_relative']}
"""

def ingest_media(
    config: ProjectConfig,
    media_path: str | Path,
    *,
    title: str,
    user_why: str,
    platform: str = "",
    creator: str = "",
    source_url: str = "",
    segment_start: float = 0.0,
    segment_end: float | None = None,
    max_frames: int = 9,
) -> dict[str, Any]:
    config.ensure_layout()
    source = Path(media_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Media file not found: {source}")
    kind = media_type(source)
    if kind == "unknown":
        raise ValueError(f"Unsupported media extension: {source.suffix}")

    ingest_id = new_id("ING")
    source_id = new_id("SRC")
    material_id = new_id("MAT")
    intake_dir = config.data_dir / "intake" / ingest_id
    stored_media = intake_dir / ("original" + source.suffix.lower())
    file_hash = _copy_and_hash(source, stored_media)

    evidence_dir = config.workbench_dir / "01-evidence" / ingest_id
    evidence_dir.mkdir(parents=True, exist_ok=True)
    visual = extract_visual_evidence(stored_media, evidence_dir, max_frames=max_frames)
    metadata = ffprobe_metadata(stored_media)
    duration = visual.duration_seconds
    if duration is None:
        duration = metadata.get("format", {}).get("duration")
        duration = float(duration) if duration else None
    end = float(segment_end if segment_end is not None else (duration or 0.0))
    if end < segment_start:
        raise ValueError("segment_end must not be earlier than segment_start")

    relative_media = stored_media.relative_to(config.root).as_posix()
    relative_evidence = evidence_dir.relative_to(config.root).as_posix()
    record: dict[str, Any] = {
        "ingest_id": ingest_id,
        "source_id": source_id,
        "material_id": material_id,
        "title": title or source.stem,
        "user_why": user_why,
        "platform": platform,
        "creator": creator,
        "source_url": source_url,
        "received_at": now_iso(),
        "media_type": kind,
        "original_path": str(source),
        "stored_media": str(stored_media),
        "media_relative": relative_media,
        "file_hash": file_hash,
        "duration_seconds": duration,
        "segment_start_seconds": segment_start,
        "segment_end_seconds": end,
        "evidence_dir": str(evidence_dir),
        "evidence_relative": relative_evidence,
        "contact_sheet": visual.contact_sheet,
        "frames": visual.frames,
        "status": "evidence_ready",
    }
    evidence = {
        "schema_version": "0.1",
        "ingest_id": ingest_id,
        "material_id": material_id,
        "source_id": source_id,
        "segment": {
            "start_seconds": segment_start,
            "end_seconds": end,
            "start_timecode": _timecode(segment_start),
            "end_timecode": _timecode(end),
        },
        "user_why": user_why,
        "media": {
            "type": kind,
            "original_path": relative_media,
            "duration_seconds": duration,
            "contact_sheet": str(Path(visual.contact_sheet).relative_to(config.root).as_posix()) if visual.contact_sheet else None,
            "ffprobe": metadata,
        },
        "frames": [
            {
                "frame_id": item["frame_id"],
                "time_seconds": item["time_seconds"],
                "path": Path(item["path"]).relative_to(config.root).as_posix(),
            }
            for item in visual.frames
        ],
        "transcript": [],
        "ocr": [],
    }

    write_json(intake_dir / "intake.json", record)
    write_json(evidence_dir / "evidence.json", evidence)
    card_path = config.vault_dir / "00-inbox" / f"{source_id} {safe_filename(record['title'])}.md"
    write_text(card_path, _render_source_card(record))
    prepare_trae_request(config, evidence_dir)
    return record

def _timecode(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d}.{milliseconds:03d}"
