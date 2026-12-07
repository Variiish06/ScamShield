"""Live call analysis over a WebSocket: the browser streams speech, the server transcribes and re-scores it.

Protocol on ``/ws/live`` (all JSON text frames, except the audio):
  client -> {"type": "start", "language": "auto" | "en" | "hi" | "kn"}
  server -> {"type": "status", "message": ...}           while the speech model loads
  server -> {"type": "ready"}
  client -> <binary frame>  one utterance: float32 little-endian samples, 16 kHz mono (the browser cuts at pauses)
  server -> {"type": "segment", "index", "text", "language", "asr_ms", "transcript", "result"}
  client -> {"type": "stop"}
  server -> {"type": "final", "transcript", "result"}   then the socket closes

Each utterance is transcribed on its own (constant cost per chunk), the last words of the transcript are passed
to Whisper as a prompt for context, and the whole transcript so far is re-analysed so the verdict updates live.
"""
from __future__ import annotations

import asyncio
import json
import re
import time
from collections import Counter

import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..asr.transcribe import _load, audio_enabled, transcribe_array
from ..pipeline import get_pipeline

router = APIRouter()

SAMPLE_RATE = 16000
MAX_CHUNK_S = 30
MAX_SESSION_S = 15 * 60
# Phrases Whisper is known to invent on silence or noise
HALLUCINATIONS = {"thank you.", "thanks for watching!", "thank you for watching.", "you", "bye.", ".", "okay."}
_REPEAT_CHAR = re.compile(r"([^\d\s])\1{4,}")


def _clean_asr_text(text: str) -> str:
    """Drop Whisper silence hallucinations, replacement chars, and token/char repetition loops."""
    cleaned = " ".join(text.replace("\ufffd", "").split()).strip()
    if not cleaned or cleaned.lower() in HALLUCINATIONS:
        return ""
    if _REPEAT_CHAR.search(cleaned):
        return ""
    words = cleaned.lower().split()
    if len(words) >= 6:
        top = Counter(words).most_common(1)[0][1]
        if (len(set(words)) / len(words) < 0.25) or (top / len(words) >= 0.65):
            return ""
    return cleaned


@router.websocket("/ws/live")
async def live(ws: WebSocket) -> None:
    await ws.accept()
    if not audio_enabled():
        await ws.send_json({"type": "error", "message": "Audio is disabled on this server."})
        await ws.close()
        return
    loop = asyncio.get_running_loop()
    pipeline = get_pipeline()
    queue: asyncio.Queue = asyncio.Queue()
    transcript, language = "", None
    index, seconds = 0, 0.0
    result = None

    async def _reader() -> None:
        try:
            while True:
                msg = await ws.receive()
                if msg.get("type") == "websocket.disconnect":
                    await queue.put(None)
                    return
                if msg.get("text") is not None:
                    data = json.loads(msg["text"])
                    await queue.put(("ctrl", data))
                    if data.get("type") == "stop":
                        return
                elif msg.get("bytes"):
                    await queue.put(("audio", msg["bytes"]))
        except WebSocketDisconnect:
            await queue.put(None)
        except Exception:
            await queue.put(None)

    reader_task = asyncio.create_task(_reader())
    try:
        while True:
            item = await queue.get()
            if item is None:
                return
            kind_msg, payload = item
            if kind_msg == "ctrl":
                kind = payload.get("type")
                if kind == "start":
                    lang = payload.get("language") or "auto"
                    language = None if lang == "auto" else lang
                    await ws.send_json({"type": "status", "message": "Loading the speech model (first time only)..."})
                    await loop.run_in_executor(None, _load)
                    await ws.send_json({"type": "ready"})
                elif kind == "stop":
                    if transcript and result is None:
                        result = await loop.run_in_executor(None, pipeline.analyze, transcript)
                    await ws.send_json({"type": "final", "transcript": transcript, "result": result})
                    await ws.close()
                    return
                continue
            raw = payload
            if not raw:
                continue
            audio = np.frombuffer(raw, dtype="<f4")
            if audio.size < SAMPLE_RATE * 0.3:
                await ws.send_json({"type": "skip", "asr_ms": 0})  # too short to hold a word
                continue
            audio = audio[: SAMPLE_RATE * MAX_CHUNK_S].astype(np.float32)
            seconds += audio.size / SAMPLE_RATE
            if seconds > MAX_SESSION_S:
                await ws.send_json({"type": "error", "message": "Session limit reached (15 minutes)."})
                continue
            t0 = time.perf_counter()
            prompt = transcript[-160:].lstrip() if transcript else None
            if prompt and " " in prompt and len(transcript) > 160:
                prompt = prompt.split(" ", 1)[1]
            asr = await loop.run_in_executor(None, transcribe_array, audio, language, prompt)
            asr_ms = round((time.perf_counter() - t0) * 1000)
            text = _clean_asr_text(asr["text"])
            if not text:
                await ws.send_json({"type": "skip", "asr_ms": asr_ms})  # heard no usable words; client keeps listening
                continue
            transcript = f"{transcript} {text}".strip()
            result = await loop.run_in_executor(None, pipeline.analyze, transcript)
            index += 1
            await ws.send_json({"type": "segment", "index": index, "text": text, "language": asr["language"],
                                "asr_ms": asr_ms, "transcript": transcript, "result": result})
    except WebSocketDisconnect:
        return
    finally:
        reader_task.cancel()
