from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from creative_library.config import ProjectConfig
from creative_library.jsonio import load_json, write_json
from creative_library.ocr import ocr_frames
from creative_library.trea import prepare_trae_request
from creative_library.transcription import transcribe_media
from creative_library.windows_asr import transcribe_with_windows_speech

def enrich_evidence(
    config: ProjectConfig,
    evidence_dir: str | Path,
    *,
    run_asr: bool = True,
    run_ocr: bool = True,
    whisper_model: str = "small",
    language: str = "zh",
    asr_engine: str = "auto",
    transcriber: Callable[..., list[dict[str, Any]]] = transcribe_media,
    ocr_runner: Callable[..., list[dict[str, Any]]] = ocr_frames,
) -> dict[str, Any]:
    directory = Path(evidence_dir).resolve()
    evidence_path = directory / "evidence.json"
    evidence = load_json(evidence_path)
    media_type = evidence.get("media", {}).get("type")
    media_path = config.root / evidence["media"]["original_path"]
    if not media_path.exists():
        raise FileNotFoundError(f"Stored media not found: {media_path}")

    if run_asr and media_type == "video":
        whisper_cache = config.data_dir / "models" / "faster-whisper"
        has_local_whisper = any(whisper_cache.rglob("model.bin")) if whisper_cache.exists() else False
        selected_engine = asr_engine
        if selected_engine == "auto":
            selected_engine = "faster-whisper" if has_local_whisper else "unavailable"
        if selected_engine == "faster-whisper":
            transcripts = transcriber(
                media_path,
                whisper_cache,
                language=language,
                model_size=whisper_model,
            )
        elif selected_engine == "windows-speech":
            transcripts = transcribe_with_windows_speech(media_path, directory)
        elif selected_engine == "unavailable":
            transcripts = []
            evidence["asr_status"] = "model_not_available"
        else:
            raise ValueError(f"Unknown ASR engine: {selected_engine}")
        evidence["transcript"] = transcripts
        evidence["transcript_engine"] = selected_engine
        write_json(directory / "transcript.json", transcripts)

    frames = []
    for item in evidence.get("frames", []):
        frame = dict(item)
        frame["path"] = str(config.root / item["path"])
        frames.append(frame)
    if run_ocr and frames:
        ocr_records = ocr_runner(frames, language="ch")
        evidence["ocr"] = ocr_records
        write_json(directory / "ocr.json", ocr_records)

    evidence["status"] = "enriched"
    write_json(evidence_path, evidence)
    prepare_trae_request(config, directory)
    return evidence
