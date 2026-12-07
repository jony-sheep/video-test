from __future__ import annotations

from pathlib import Path
from typing import Any

def transcribe_media(
    media_path: str | Path,
    model_cache_dir: str | Path,
    *,
    language: str = "zh",
    model_size: str = "small",
    device: str = "cpu",
    compute_type: str = "int8",
) -> list[dict[str, Any]]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise RuntimeError(
            "Faster-Whisper is not installed. Run: "
            ".\\.venv\\Scripts\\python.exe -m pip install faster-whisper"
        ) from error

    cache = Path(model_cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    model = WhisperModel(
        model_size,
        device=device,
        compute_type=compute_type,
        download_root=str(cache),
    )
    segments, _info = model.transcribe(
        str(media_path),
        language=language,
        vad_filter=True,
        beam_size=5,
    )
    records = []
    for index, segment in enumerate(segments, start=1):
        text = segment.text.strip()
        if not text:
            continue
        records.append({
            "transcript_id": f"TR-{index:03d}",
            "start_seconds": round(float(segment.start), 3),
            "end_seconds": round(float(segment.end), 3),
            "text": text,
            "avg_logprob": getattr(segment, "avg_logprob", None),
            "no_speech_prob": getattr(segment, "no_speech_prob", None),
        })
    return records
