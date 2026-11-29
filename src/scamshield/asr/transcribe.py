"""Offline speech-to-text with faster-whisper (small, int8, CPU). Optional feature.

Disable with env ``SCAMSHIELD_AUDIO=0``. The model (~460 MB) downloads on first use and is cached.
"""
from __future__ import annotations

import os
from typing import Dict, Optional

_MODEL = None
WHISPER_SIZE = os.environ.get("SCAMSHIELD_WHISPER", "small")


def audio_enabled() -> bool:
    """True unless disabled via SCAMSHIELD_AUDIO=0 or faster-whisper is not installed."""
    if os.environ.get("SCAMSHIELD_AUDIO", "1") == "0":
        return False
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def _load():
    global _MODEL
    if _MODEL is None:
        from faster_whisper import WhisperModel
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _MODEL = WhisperModel(WHISPER_SIZE, device=device, compute_type="int8" if device == "cpu" else "float16",
                              cpu_threads=os.cpu_count() or 4)
    return _MODEL


def transcribe_array(audio, language: Optional[str] = None, prompt: Optional[str] = None) -> Dict:
    """Transcribe one live chunk: a float32 numpy array of 16 kHz mono samples.

    ``prompt`` (the end of the transcript so far) gives Whisper context across chunk boundaries.
    """
    model = _load()
    segments, info = model.transcribe(audio, language=language, beam_size=1, vad_filter=True,
                                      initial_prompt=prompt or None, condition_on_previous_text=False,
                                      temperature=0.0)  # no temperature-fallback retries: keeps latency steady
    text = " ".join(s.text.strip() for s in segments).strip()
    return {"text": text, "language": info.language, "language_probability": round(float(info.language_probability), 3)}


def transcribe(path: str, language: Optional[str] = None) -> Dict:
    """Transcribe an audio file (wav/mp3/m4a/ogg/opus). Language is auto-detected unless given."""
    model = _load()
    segments, info = model.transcribe(path, language=language, beam_size=1, vad_filter=True)
    text = " ".join(s.text.strip() for s in segments).strip()
    return {"transcript": text, "language": info.language, "language_probability": round(float(info.language_probability), 3),
            "duration_s": round(float(info.duration), 1)}
