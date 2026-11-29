"""FastAPI backend + static single-page UI."""
from __future__ import annotations

import json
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
from ..explain.attribution import explain_words
from .live import router as live_router
from .schemas import AnalysisResponse, ExplainRequest, HealthResponse, TextRequest
from .whatsapp import router as whatsapp_router

STATIC = ROOT / "app" / "static"
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".opus", ".webm", ".flac", ".aac"}
MAX_AUDIO_BYTES = 25 * 1024 * 1024
MAX_EXPLAIN_CHARS = 1000


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_pipeline()  # load models once at startup
    yield


app = FastAPI(title="ScamShield", version="1.0", lifespan=lifespan,
              description="Explainable detection of digital-arrest and financial scam messages in code-mixed Indian languages.")
app.include_router(whatsapp_router)
app.include_router(live_router)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", model_used=get_pipeline().model_used, audio_enabled=audio_enabled())


@app.get("/examples")
def examples() -> list:
    return EXAMPLES


@app.post("/analyze/text", response_model=AnalysisResponse)
def analyze_text(req: TextRequest) -> dict:
    return get_pipeline().analyze(req.text)


@app.post("/explain/words")
def explain(req: ExplainRequest) -> dict:
    """Which words push the model's scam probability up or down (occlusion or LIME)."""
    if req.method not in ("occlusion", "lime"):
        raise HTTPException(400, "method must be 'occlusion' or 'lime'")
    return explain_words(req.text[:MAX_EXPLAIN_CHARS], get_pipeline().p_scam_batch, req.method)


SAMPLES = ROOT / "data" / "samples" / "audio"


@app.get("/samples")
def samples() -> list:
    """Sample call recordings for the Live call page."""
    if not SAMPLES.exists():
        return []
    files = sorted(p.name for p in SAMPLES.iterdir() if p.suffix.lower() in AUDIO_EXT)
    return [{"label": _sample_label(f), "url": f"/samples-audio/{f}"} for f in files]


def _sample_label(name: str) -> str:
    """scam_digital_arrest_en.wav -> 'Scam call: digital arrest (English)'."""
    parts = name.rsplit(".", 1)[0].split("_")
    kind = {"scam": "Scam call", "legit": "Genuine call"}.get(parts[0], parts[0].title())
    lang = {"en": "English", "hinglish": "Hinglish", "kanglish": "Kanglish", "hi": "Hindi", "kn": "Kannada"}.get(parts[-1])
    topic = " ".join(parts[1:-1] if lang else parts[1:])
    return f"{kind}: {topic}" + (f" ({lang})" if lang else "")


@app.get("/metrics")
def metrics() -> dict:
    """Evaluation results (from `make eval`) for the Results page."""
    path = ROOT / "reports" / "metrics_eval.json"
    if not path.exists():
        raise HTTPException(404, "No evaluation results yet. Run `make eval`.")
    data = json.loads(path.read_text(encoding="utf-8"))
    data.pop("errors", None)  # error examples are large and already in RESULTS.md
    return data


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
if SAMPLES.exists():
    app.mount("/samples-audio", StaticFiles(directory=str(SAMPLES)), name="samples-audio")
if (ROOT / "reports" / "figures").exists():
    app.mount("/figures", StaticFiles(directory=str(ROOT / "reports" / "figures")), name="figures")
