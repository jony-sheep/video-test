from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

@dataclass(frozen=True)
class EvidenceMedia:
    media_type: str
    duration_seconds: float | None
    frames: list[dict[str, Any]]
    contact_sheet: str | None

def read_image_unicode(path: str | Path):
    import cv2
    import numpy as np

    data = np.fromfile(str(path), dtype=np.uint8)
    if data.size == 0:
        return None
    return cv2.imdecode(data, cv2.IMREAD_COLOR)

def write_image_unicode(path: str | Path, image) -> bool:
    import cv2

    destination = Path(path)
    suffix = destination.suffix or ".jpg"
    ok, encoded = cv2.imencode(suffix, image)
    if not ok:
        return False
    encoded.tofile(str(destination))
    return True

def media_type(path: str | Path) -> str:
    suffix = Path(path).suffix.lower()
    if suffix in VIDEO_SUFFIXES:
        return "video"
    if suffix in IMAGE_SUFFIXES:
        return "image"
    return "unknown"

TOOL_CANDIDATES = {
    "ffmpeg": [
        r"D:\Trae CN\resources\app\bin\ffmpeg.exe",
        r"D:\ffmpeg\bin\ffmpeg.exe",
        r"D:\ffmpeg\win64\bin\ffmpeg.exe",
    ],
    "ffprobe": [
        r"D:\Trae CN\resources\app\bin\ffprobe.exe",
        r"D:\ffmpeg\bin\ffprobe.exe",
        r"D:\ffmpeg\win64\bin\ffprobe.exe",
    ],
}

def available_binary(name: str) -> str | None:
    override = os.environ.get(name.upper() + "_PATH")
    if override and Path(override).is_file():
        return override
    on_path = shutil.which(name)
    if on_path:
        return on_path
    for candidate in TOOL_CANDIDATES.get(name, []):
        if Path(candidate).is_file():
            return candidate
    return None

def ffprobe_metadata(path: str | Path) -> dict[str, Any]:
    executable = available_binary("ffprobe")
    if not executable:
        return {}
    command = [
        executable,
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        return {"error": result.stderr.strip()}
    import json
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {}

def extract_visual_evidence(
    media_path: str | Path,
    output_dir: str | Path,
    max_frames: int = 9,
) -> EvidenceMedia:
    import cv2
    import numpy as np

    source = Path(media_path)
    destination = Path(output_dir)
    frame_dir = destination / "frames"
    frame_dir.mkdir(parents=True, exist_ok=True)
    kind = media_type(source)
    frame_rows: list[dict[str, Any]] = []
    duration: float | None = None

    if kind == "image":
        image = read_image_unicode(source)
        if image is None:
            raise ValueError(f"Unable to read image: {source}")
        frame_path = frame_dir / "F001.jpg"
        if not write_image_unicode(frame_path, image):
            raise ValueError(f"Unable to write frame: {frame_path}")
        frame_rows.append({"frame_id": "F001", "time_seconds": 0.0, "path": str(frame_path)})
    elif kind == "video":
        capture = cv2.VideoCapture(str(source))
        if not capture.isOpened():
            raise ValueError(f"Unable to read video: {source}")
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
        duration = frame_count / fps if frame_count and fps else None
        if duration is None:
            metadata = ffprobe_metadata(source)
            probe_duration = metadata.get("format", {}).get("duration")
            duration = float(probe_duration) if probe_duration else None
        count = max(1, min(max_frames, frame_count or max_frames))
        if frame_count > 0:
            indices = sorted({round(index * (frame_count - 1) / max(count - 1, 1)) for index in range(count)})
        else:
            indices = [index * 30 for index in range(count)]
        for sequence, frame_index in enumerate(indices, start=1):
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))
            ok, frame = capture.read()
            if not ok:
                continue
            frame_id = f"F{sequence:03d}"
            frame_path = frame_dir / f"{frame_id}.jpg"
            write_image_unicode(frame_path, frame)
            frame_rows.append({
                "frame_id": frame_id,
                "time_seconds": round(frame_index / fps, 3) if fps else None,
                "path": str(frame_path),
            })
        capture.release()
    else:
        raise ValueError(f"Unsupported media type: {source.suffix}")

    contact_sheet = None
    if frame_rows:
        sheet_path = destination / "contact-sheet.jpg"
        make_contact_sheet(frame_rows, sheet_path, cv2, np)
        contact_sheet = str(sheet_path)

    return EvidenceMedia(
        media_type=kind,
        duration_seconds=duration,
        frames=frame_rows,
        contact_sheet=contact_sheet,
    )

def make_contact_sheet(
    frames: list[dict[str, Any]],
    output_path: str | Path,
    cv2: Any,
    np: Any,
    cell_width: int = 320,
    cell_height: int = 200,
) -> None:
    columns = 3
    rows = max(1, (len(frames) + columns - 1) // columns)
    canvas = np.zeros((rows * cell_height, columns * cell_width, 3), dtype=np.uint8)
    for index, item in enumerate(frames):
        image = read_image_unicode(item["path"])
        if image is None:
            continue
        height, width = image.shape[:2]
        scale = min(cell_width / max(width, 1), (cell_height - 24) / max(height, 1))
        resized = cv2.resize(image, (max(1, int(width * scale)), max(1, int(height * scale))))
        row, column = divmod(index, columns)
        x = column * cell_width + (cell_width - resized.shape[1]) // 2
        y = row * cell_height + 24
        canvas[y:y + resized.shape[0], x:x + resized.shape[1]] = resized
        label = f"{item['frame_id']}  t={item.get('time_seconds')}"
        cv2.putText(canvas, label, (column * cell_width + 8, row * cell_height + 17),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (240, 240, 240), 1, cv2.LINE_AA)
    write_image_unicode(output_path, canvas)
