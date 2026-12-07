from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from creative_library.audio import extract_audio_wav


def transcribe_with_windows_speech(media_path: str | Path, evidence_dir: str | Path) -> list[dict[str, Any]]:
    directory = Path(evidence_dir)
    directory.mkdir(parents=True, exist_ok=True)
    wav_path = directory / "audio-16k.wav"
    result_path = directory / "windows-transcript.json"
    duration = extract_audio_wav(media_path, wav_path)
    if duration <= 0:
        return []
    script_path = Path(__file__).resolve().parents[2] / "scripts" / "transcribe-windows.ps1"
    command = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script_path),
        "-InputWav",
        str(wav_path),
        "-OutputJson",
        str(result_path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise RuntimeError(
            "Windows speech recognition failed: "
            + (completed.stderr.strip() or completed.stdout.strip())
        )
    if not result_path.exists():
        raise RuntimeError("Windows speech recognition produced no result file.")
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        return [payload]
    return payload
