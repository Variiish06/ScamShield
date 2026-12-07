"""Offline speech-to-text with faster-whisper (small, int8, CPU). Optional feature.

Disable with env ``SCAMSHIELD_AUDIO=0``. The model (~460 MB) downloads on first use and is cached.
"""
from __future__ import annotations

import os
import re
from typing import Dict, Optional

_MODEL = None
WHISPER_SIZE = os.environ.get("SCAMSHIELD_WHISPER", "small")
_KN_PROMPT = "ನಮಸ್ಕಾರ, ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿ."
_HAS_KN = re.compile(r"[\u0c80-\u0cff]")
_HAS_DEV = re.compile(r"[\u0900-\u097f]")


def _devanagari_to_kannada(text: str) -> str:
    """Map Whisper's accidental Devanagari output for Kannada speech to Kannada Unicode."""
    if not _HAS_DEV.search(text):
        return text
    extra = {"\u0964": ".", "\u0965": ".", "\u0949": "\u0cca", "\u0945": "\u0cc6",
             "\u0911": "\u0c92", "\u090d": "\u0c8e", "\u093c": "",
             "\u0929": "\u0ca8", "\u0931": "\u0cb1", "\u0934": "\u0cb3", "\u0904": "\u0c8e",
             "\u0958": "\u0c95", "\u0959": "\u0c96", "\u095a": "\u0c97", "\u095b": "\u0c9c",
             "\u095c": "\u0ca1", "\u095d": "\u0ca2", "\u095e": "\u0cab", "\u095f": "\u0caf"}
    out = []
    for ch in text:
        if ch in extra:
            out.append(extra[ch])
        elif "\u0901" <= ch <= "\u094d" or "\u0966" <= ch <= "\u096f":
            out.append(chr(ord(ch) + 0x0380))
        else:
            out.append(ch)
    return "".join(out)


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
    eff_prompt = prompt or None
    if language == "kn" and (not eff_prompt or not _HAS_KN.search(eff_prompt)):
        eff_prompt = f"{_KN_PROMPT} {eff_prompt}".strip() if eff_prompt else _KN_PROMPT
    segments, info = model.transcribe(
        audio,
        language=language,
        beam_size=1,
        vad_filter=True,
        initial_prompt=eff_prompt,
        condition_on_previous_text=False,
        temperature=0.0,
        compression_ratio_threshold=2.2,
        no_speech_threshold=0.6,
        repetition_penalty=1.15,
        no_repeat_ngram_size=3,
    )
    text = " ".join(s.text.strip() for s in segments).strip()
    if language == "kn":
        text = _devanagari_to_kannada(text)
    return {"text": text, "language": info.language, "language_probability": round(float(info.language_probability), 3)}


def transcribe(path: str, language: Optional[str] = None) -> Dict:
    """Transcribe an audio file (wav/mp3/m4a/ogg/opus). Language is auto-detected unless given."""
    model = _load()
    segments, info = model.transcribe(path, language=language, beam_size=1, vad_filter=True)
    text = " ".join(s.text.strip() for s in segments).strip()
    return {"transcript": text, "language": info.language, "language_probability": round(float(info.language_probability), 3),
            "duration_s": round(float(info.duration), 1)}
