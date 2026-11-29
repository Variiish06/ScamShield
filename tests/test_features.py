"""Tests for the risk checker, word-importance explanations and the live-call WebSocket."""
import numpy as np
import pytest
from fastapi.testclient import TestClient

from scamshield.api.app import app
from scamshield.explain.attribution import explain_words
from scamshield.risk.entities import check_url, extract_entities


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _by_text(res):
    return {e["text"]: e for e in res["entities"]}


def test_risk_flags_lookalike_and_shortener_links():
    ents = _by_text(extract_entities("Update now: sbi-yono-pan.cc/update or bit.ly/kbc-win or amaz0n-offers.xyz"))
    assert ents["sbi-yono-pan.cc/update"]["risk"] == "high"
    assert ents["bit.ly/kbc-win"]["risk"] == "high"
    assert ents["amaz0n-offers.xyz"]["risk"] == "high"


def test_risk_marks_official_domains_and_helplines():
    ents = _by_text(extract_entities("Visit https://www.hdfcbank.com or report at 1930 and cybercrime.gov.in"))
    assert ents["https://www.hdfcbank.com"]["risk"] == "official"
    assert ents["1930"]["risk"] == "official"
    assert ents["cybercrime.gov.in"]["risk"] == "official"


def test_risk_upi_phone_amount_and_apk():
    res = extract_entities("Pay Rs 5,000 to cbi.officer@ybl, call +92 301 5551234, install http://10.0.0.2/app.apk")
    types = {e["type"]: e for e in res["entities"]}
    assert types["upi"]["risk"] == "medium" and types["phone"]["risk"] == "medium"
    assert types["amount"]["text"] == "Rs 5,000"
    assert types["url"]["risk"] == "high"
    assert res["worst"] == "high"


def test_risk_ignores_otps_and_missing_spaces():
    res = extract_entities("Your OTP is 482913. Main CBI officer hoon, transfer karo.In ghante me.")
    assert not [e for e in res["entities"] if e["type"] in ("url", "phone")]


def test_check_url_typosquat():
    assert check_url("https://paytrn-kyc.online/login")["risk"] == "high"
    assert check_url("https://github.com/x")["risk"] == "low"


def test_occlusion_weights_point_at_the_trigger_word():
    # Toy model: probability rises only when the word "transfer" is present
    predict = lambda texts: [0.9 if "transfer" in t else 0.1 for t in texts]
    x = explain_words("please transfer the money today", predict, "occlusion")
    weights = {u["text"]: u["weight"] for u in x["units"]}
    assert weights["transfer"] == pytest.approx(0.8)
    assert all(w == 0 for k, w in weights.items() if k != "transfer")
    assert x["top_scam"][0]["text"] == "transfer"


def test_lime_recovers_the_trigger_word():
    predict = lambda texts: [0.9 if "transfer" in t else 0.1 for t in texts]
    x = explain_words("please transfer the money today now", predict, "lime")
    assert x["top_scam"][0]["text"] == "transfer"
    assert x["r2"] > 0.9


def test_explain_endpoint_and_risk_in_analysis(client):
    r = client.post("/explain/words", json={"text": "Transfer 50000 to the RBI safe account now", "method": "occlusion"})
    assert r.status_code == 200 and len(r.json()["units"]) == 8
    assert client.post("/explain/words", json={"text": "x", "method": "shap"}).status_code == 400
    j = client.post("/analyze/text", json={"text": "Click bit.ly/abc to update KYC"}).json()
    assert j["risk"]["worst"] == "high"


def test_metrics_and_samples_endpoints(client):
    m = client.get("/metrics")
    if m.status_code == 200:
        assert "sets" in m.json() and "errors" not in m.json()
    s = client.get("/samples")
    assert s.status_code == 200 and isinstance(s.json(), list)


def test_live_socket_start_stop_without_audio(client, monkeypatch):
    import scamshield.api.live as live
    monkeypatch.setattr(live, "_load", lambda: None)  # do not load Whisper in tests
    monkeypatch.setattr(live, "audio_enabled", lambda: True)
    with client.websocket_connect("/ws/live") as ws:
        ws.send_json({"type": "start", "language": "en"})
        assert ws.receive_json()["type"] == "status"
        assert ws.receive_json()["type"] == "ready"
        ws.send_bytes(np.zeros(100, dtype="<f4").tobytes())  # too short: skipped
        assert ws.receive_json()["type"] == "skip"
        ws.send_json({"type": "stop"})
        final = ws.receive_json()
        assert final["type"] == "final" and final["transcript"] == "" and final["result"] is None


def test_live_socket_transcribes_and_scores(client, monkeypatch):
    import scamshield.api.live as live
    monkeypatch.setattr(live, "_load", lambda: None)
    monkeypatch.setattr(live, "audio_enabled", lambda: True)
    said = iter(["I am calling from CBI, you are under digital arrest.", "Do not tell anyone and transfer 2 lakh now."])
    monkeypatch.setattr(live, "transcribe_array",
                        lambda audio, language=None, prompt=None: {"text": next(said), "language": "en", "language_probability": 0.99})
    with client.websocket_connect("/ws/live") as ws:
        ws.send_json({"type": "start", "language": "auto"})
        ws.receive_json(); ws.receive_json()
        chunk = np.zeros(16000, dtype="<f4").tobytes()
        ws.send_bytes(chunk)
        first = ws.receive_json()
        ws.send_bytes(chunk)
        second = ws.receive_json()
        assert first["type"] == second["type"] == "segment"
        assert second["transcript"].startswith("I am calling from CBI")
        assert second["result"]["verdict"] in ("SCAM", "SUSPICIOUS") and second["result"]["tactics"]
        ws.send_json({"type": "stop"})
        assert ws.receive_json()["result"]["verdict"] == second["result"]["verdict"]
