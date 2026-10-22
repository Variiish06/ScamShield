"""Twilio WhatsApp webhook (stub). Works without credentials: replies are returned as TwiML.

Setup (see README "WhatsApp bot"):
1. Start the app (`make app`), then expose it: `ngrok http 8000`.
2. In the Twilio console -> Messaging -> Try it out -> WhatsApp sandbox, set
   "When a message comes in" to  https://<ngrok-id>.ngrok-free.app/whatsapp/webhook  (HTTP POST).
3. Join the sandbox from your phone and send any message.
Voice notes need TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN env vars so the media can be downloaded.
"""
from __future__ import annotations

import os
import tempfile
from xml.sax.saxutils import escape

from fastapi import APIRouter, Form, Response

router = APIRouter()
EMOJI = {"SCAM": "🚨", "SUSPICIOUS": "⚠️", "SAFE": "✅"}


def format_reply(res: dict) -> str:
    """Short WhatsApp-friendly reply (EN + KN)."""
    cat = res["category"].replace("_", " ")
    head = f"{EMOJI.get(res['verdict'], '')} *{res['verdict']}* ({int(round(res['probability'] * 100))}% risk) - {cat}"
    return f"{head}\n\n{res['explanation_en']}\n\n{res['explanation_kn']}"


def twiml(message: str) -> Response:
    xml = f'<?xml version="1.0" encoding="UTF-8"?><Response><Message>{escape(message)}</Message></Response>'
    return Response(content=xml, media_type="application/xml")


def _download_media(url: str) -> str:
    import httpx
    sid, token = os.environ.get("TWILIO_ACCOUNT_SID"), os.environ.get("TWILIO_AUTH_TOKEN")
    if not (sid and token):
        raise RuntimeError("TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN not set")
    r = httpx.get(url, auth=(sid, token), follow_redirects=True, timeout=60)
    r.raise_for_status()
    fd, path = tempfile.mkstemp(suffix=".ogg")
    with os.fdopen(fd, "wb") as f:
        f.write(r.content)
    return path


@router.post("/whatsapp/webhook")
def whatsapp_webhook(Body: str = Form(""), NumMedia: int = Form(0), MediaUrl0: str = Form(""),
                     MediaContentType0: str = Form("")) -> Response:
    """Twilio calls this for each incoming WhatsApp message."""
    from ..pipeline import get_pipeline
    text = Body
    if NumMedia and MediaContentType0.startswith("audio"):
        try:
            from ..asr.transcribe import transcribe
            path = _download_media(MediaUrl0)
            try:
                text = transcribe(path)["transcript"]
            finally:
                os.remove(path)
        except Exception as e:
            return twiml(f"Sorry, I could not process the voice note ({e}). Please forward the text instead.")
    if not text.strip():
        return twiml("Send me a suspicious message (text or voice note) and I will check it. / ಸಂದೇಶವನ್ನು ಕಳುಹಿಸಿ.")
    return twiml(format_reply(get_pipeline().analyze(text)))
