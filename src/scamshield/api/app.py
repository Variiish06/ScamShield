"""FastAPI backend + static single-page UI."""
from __future__ import annotations

import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ..asr.transcribe import audio_enabled, transcribe
from ..data.schema import ROOT
from ..pipeline import get_pipeline
from .examples import EXAMPLES
from .schemas import AnalysisResponse, HealthResponse, TextRequest
from .whatsapp import router as whatsapp_router

STATIC = ROOT / "app" / "static"
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".opus", ".webm", ".flac", ".aac"}
MAX_AUDIO_BYTES = 25 * 1024 * 1024


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_pipeline()  # load models once at startup
    yield


app = FastAPI(title="ScamShield", version="1.0", lifespan=lifespan,
              description="Explainable detection of digital-arrest and financial scam messages in code-mixed Indian languages.")
app.include_router(whatsapp_router)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", model_used=get_pipeline().model_used, audio_enabled=audio_enabled())


@app.get("/examples")
def examples() -> list:
    return EXAMPLES


@app.post("/analyze/text", response_model=AnalysisResponse)
def analyze_text(req: TextRequest) -> dict:
    return get_pipeline().analyze(req.text)


@app.post("/analyze/audio", response_model=AnalysisResponse)
async def analyze_audio(file: UploadFile = File(...)) -> dict:
    if not audio_enabled():
        raise HTTPException(503, "Audio input is disabled (SCAMSHIELD_AUDIO=0 or faster-whisper missing).")
    ext = Path(file.filename or "").suffix.lower()
    if ext not in AUDIO_EXT:
        raise HTTPException(400, f"Unsupported audio type '{ext}'. Use one of {sorted(AUDIO_EXT)}.")
    data = await file.read()
    if not data:
        raise HTTPException(400, "Empty audio file.")
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "Audio file too large (max 25 MB).")
    fd, tmp = tempfile.mkstemp(suffix=ext)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        try:
            asr = transcribe(tmp)
        except Exception as e:
            raise HTTPException(422, f"Could not decode/transcribe audio: {e}")
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    res = get_pipeline().analyze(asr["transcript"])
    res["transcript"] = asr["transcript"]
    res["audio_language"] = asr["language"]
    if not asr["transcript"]:
        res["notes"] = res.get("notes", []) + ["No speech detected in the audio."]
    return res


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")
