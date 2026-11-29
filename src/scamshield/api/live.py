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
import time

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


@router.websocket("/ws/live")
async def live(ws: WebSocket) -> None:
    await ws.accept()
    if not audio_enabled():
        await ws.send_json({"type": "error", "message": "Audio is disabled on this server."})
        await ws.close()
        return
    loop = asyncio.get_running_loop()
    pipeline = get_pipeline()
    transcript, language, locked = "", None, False
    index, seconds = 0, 0.0
    result = None
    try:
        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                return
            if msg.get("text") is not None:
                data = json.loads(msg["text"])
                kind = data.get("type")
                if kind == "start":
                    lang = data.get("language") or "auto"
                    language, locked = (None, False) if lang == "auto" else (lang, True)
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
            raw = msg.get("bytes")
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
            prompt = transcript[-200:] if transcript else None
            asr = await loop.run_in_executor(None, transcribe_array, audio, language, prompt)
            asr_ms = round((time.perf_counter() - t0) * 1000)
            text = asr["text"].strip()
            if not text or text.lower() in HALLUCINATIONS:
                await ws.send_json({"type": "skip", "asr_ms": asr_ms})  # heard no words; client keeps listening
                continue
            if not locked and asr["language_probability"] >= 0.6:
                language, locked = asr["language"], True  # keep one language so chunks stay consistent
            transcript = f"{transcript} {text}".strip()
            result = await loop.run_in_executor(None, pipeline.analyze, transcript)
            index += 1
            await ws.send_json({"type": "segment", "index": index, "text": text, "language": asr["language"],
                                "asr_ms": asr_ms, "transcript": transcript, "result": result})
    except WebSocketDisconnect:
        return
