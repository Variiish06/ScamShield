"""Pydantic request/response schemas."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TextRequest(BaseModel):
    text: str = Field("", description="Message to analyse (any length; truncated to 2000 chars)")


class SpanOut(BaseModel):
    start: int
    end: int
    label: str
    text: str


class AnalysisResponse(BaseModel):
    text: str
    verdict: str = Field(..., description="SCAM | SUSPICIOUS | SAFE")
    probability: float = Field(..., description="Model probability that the message is a scam")
    category: str
    category_probs: Dict[str, float] = {}
    spans: List[SpanOut] = []
    tactics: List[str] = []
    explanation_en: str
    explanation_kn: str
    model_used: str
    notes: List[str] = []
    latency_ms: float = 0.0
    risk: Optional[Dict[str, Any]] = Field(None, description="Links, phone numbers, UPI IDs and amounts with risk levels")
    transcript: Optional[str] = None
    audio_language: Optional[str] = None


class ExplainRequest(BaseModel):
    text: str = Field("", description="Message to explain")
    method: str = Field("occlusion", description="occlusion (fast) | lime (slower)")


class HealthResponse(BaseModel):
    status: str
    model_used: str
    audio_enabled: bool
