from __future__ import annotations

import wave
from pathlib import Path


def extract_audio_wav(
    media_path: str | Path,
    output_path: str | Path,
    *,
    sample_rate: int = 16000,
) -> float:
    try:
        import av
    except ImportError as error:
        raise RuntimeError("PyAV is required for audio extraction.") from error

    source = Path(media_path)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    container = av.open(str(source))
    try:
        audio_stream = next((stream for stream in container.streams if stream.type == "audio"), None)
        if audio_stream is None:
            raise ValueError(f"No audio stream found: {source}")
        resampler = av.AudioResampler(format="s16", layout="mono", rate=sample_rate)
        total_samples = 0
        with wave.open(str(destination), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(sample_rate)
            for decoded in container.decode(audio_stream):
                converted_frames = resampler.resample(decoded)
                if converted_frames is None:
                    continue
                if not isinstance(converted_frames, (list, tuple)):
                    converted_frames = [converted_frames]
                for frame in converted_frames:
                    array = frame.to_ndarray()
                    payload = array.tobytes()
                    output.writeframes(payload)
                    total_samples += len(payload) // 2
    finally:
        container.close()
    return total_samples / sample_rate
