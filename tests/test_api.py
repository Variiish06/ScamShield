"""API endpoint tests via FastAPI TestClient."""
import pytest
from fastapi.testclient import TestClient

from scamshield.api.app import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_analyze_text_scam(client):
    r = client.post("/analyze/text", json={"text": "You are under digital arrest by CBI. Do not tell anyone. "
                                                    "Transfer Rs 50,000 to the RBI safe account now."})
    assert r.status_code == 200
    j = r.json()
    for k in ["verdict", "probability", "category", "spans", "explanation_en", "explanation_kn", "model_used"]:
        assert k in j
    assert j["verdict"] in ("SCAM", "SUSPICIOUS")


def test_analyze_text_empty(client):
    r = client.post("/analyze/text", json={"text": ""})
    assert r.status_code == 200 and r.json()["verdict"] == "SAFE"


def test_analyze_text_bad_payload(client):
    assert client.post("/analyze/text", json={"text": 123}).status_code == 422


def test_ui_and_examples(client):
    assert client.get("/").status_code == 200
    assert "ScamShield" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert len(client.get("/examples").json()) == 8


def test_audio_rejects_wrong_type(client):
    r = client.post("/analyze/audio", files={"file": ("note.txt", b"hello", "text/plain")})
    assert r.status_code in (400, 503)


def test_whatsapp_webhook_returns_twiml(client):
    r = client.post("/whatsapp/webhook", data={"Body": "Your KYC expired. Click bit.ly/abc and enter your OTP now."})
    assert r.status_code == 200 and "<Response><Message>" in r.text and "1930" in r.text
