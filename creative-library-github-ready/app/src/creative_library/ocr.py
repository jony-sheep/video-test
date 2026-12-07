from __future__ import annotations

import os
from pathlib import Path
from typing import Any

def _iter_paddle_items(node: Any):
    if node is None:
        return
    if hasattr(node, "json"):
        payload = getattr(node, "json")
        if callable(payload):
            payload = payload()
        if isinstance(payload, dict):
            yield from _iter_paddle_items(payload)
        return
    if isinstance(node, dict):
        texts = node.get("rec_texts")
        scores = node.get("rec_scores")
        polygons = node.get("rec_polys")
        if polygons is None:
            polygons = node.get("dt_polys")
        if isinstance(texts, list) and isinstance(scores, list):
            for index, text in enumerate(texts):
                bbox = None
                if polygons is not None and index < len(polygons):
                    polygon = polygons[index]
                    bbox = polygon.tolist() if hasattr(polygon, "tolist") else polygon
                yield {
                    "text": str(text),
                    "confidence": float(scores[index]) if index < len(scores) else None,
                    "bbox": bbox,
                }
            return
        for value in node.values():
            yield from _iter_paddle_items(value)
        return
    if isinstance(node, (list, tuple)):
        if len(node) == 2 and isinstance(node[0], str) and isinstance(node[1], (int, float)):
            yield {"text": node[0], "confidence": float(node[1]), "bbox": None}
            return
        for value in node:
            yield from _iter_paddle_items(value)

def _ocr_with_paddle(
    frames: list[dict[str, Any]],
    *,
    language: str,
) -> list[dict[str, Any]]:
    try:
        from paddleocr import PaddleOCR
    except ImportError as error:
        raise RuntimeError(
            "PaddleOCR is not installed. Run: "
            ".\\.venv\\Scripts\\python.exe -m pip install paddlepaddle paddleocr"
        ) from error

    try:
        reader = PaddleOCR(
            lang=language,
            ocr_version="PP-OCRv5",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )
    except TypeError:
        reader = PaddleOCR(
            lang=language,
            ocr_version="PP-OCRv5",
            use_angle_cls=True,
            show_log=False,
        )

    records: list[dict[str, Any]] = []
    sequence = 0
    for frame in frames:
        frame_path = Path(frame["path"])
        if not frame_path.exists():
            continue
        if hasattr(reader, "predict"):
            raw = reader.predict(input=str(frame_path))
        else:
            raw = reader.ocr(str(frame_path), cls=True)
        for item in _iter_paddle_items(raw):
            text = str(item.get("text", "")).strip()
            if not text:
                continue
            sequence += 1
            records.append({
                "ocr_id": f"OCR-{sequence:03d}",
                "frame_id": frame["frame_id"],
                "text": text,
                "confidence": item.get("confidence"),
                "bbox": item.get("bbox"),
                "engine": "paddleocr",
            })
    return records

def _ocr_with_rapidocr(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError as error:
        raise RuntimeError(
            "RapidOCR is not installed. Run: "
            ".\\\\.venv\\\\Scripts\\\\python.exe -m pip install rapidocr-onnxruntime"
        ) from error

    reader = RapidOCR()
    records: list[dict[str, Any]] = []
    sequence = 0
    for frame in frames:
        frame_path = Path(frame["path"])
        if not frame_path.exists():
            continue
        raw, _elapsed = reader(str(frame_path))
        for item in raw or []:
            if len(item) < 3:
                continue
            bbox, text, confidence = item[0], str(item[1]).strip(), item[2]
            if not text:
                continue
            sequence += 1
            records.append({
                "ocr_id": f"OCR-{sequence:03d}",
                "frame_id": frame["frame_id"],
                "text": text,
                "confidence": float(confidence),
                "bbox": bbox,
                "engine": "rapidocr",
            })
    return records

def ocr_frames(
    frames: list[dict[str, Any]],
    *,
    language: str = "ch",
    provider: str | None = None,
) -> list[dict[str, Any]]:
    selected = provider or os.environ.get("OCR_PROVIDER", "rapidocr")
    if selected == "paddleocr":
        return _ocr_with_paddle(frames, language=language)
    if selected == "rapidocr":
        return _ocr_with_rapidocr(frames)
    if selected != "auto":
        raise ValueError(f"Unknown OCR provider: {selected}")

    try:
        return _ocr_with_paddle(frames, language=language)
    except Exception as paddle_error:
        try:
            return _ocr_with_rapidocr(frames)
        except Exception as rapid_error:
            raise RuntimeError(
                f"Both OCR engines failed. PaddleOCR: {paddle_error}; "
                f"RapidOCR: {rapid_error}"
            ) from rapid_error
