"""Joint MuRIL model and runtime predictor (verdict + category + BIO tactic spans)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List

os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
os.environ.setdefault("USE_TF", "0")

import torch
import torch.nn as nn
from transformers import AutoConfig, AutoModel, AutoTokenizer

from ..data.schema import CATEGORIES
from .decode import decode_bio_word_spans


class JointModel(nn.Module):
    """Shared transformer encoder with verdict, category, and BIO token heads."""

    def __init__(self, config, num_categories: int, num_bio_tags: int) -> None:
        super().__init__()
        self.encoder = AutoModel.from_config(config)
        hidden = config.hidden_size
        self.verdict_head = nn.Linear(hidden, 2)
        self.category_head = nn.Linear(hidden, num_categories)
        self.token_head = nn.Linear(hidden, num_bio_tags)

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor, token_type_ids: torch.Tensor | None = None):
        kwargs = {"input_ids": input_ids, "attention_mask": attention_mask}
        if token_type_ids is not None:
            kwargs["token_type_ids"] = token_type_ids
        seq_out = self.encoder(**kwargs).last_hidden_state
        cls_out = seq_out[:, 0, :]
        return self.verdict_head(cls_out), self.category_head(cls_out), self.token_head(seq_out)


class JointPredictor:
    """Loads the trained joint transformer checkpoint for CPU/GPU inference."""

    def __init__(self, model_dir: Path | str) -> None:
        self.model_dir = Path(model_dir)
        meta = json.loads((self.model_dir / "meta.json").read_text(encoding="utf-8"))
        self.name: str = meta.get("encoder", "google/muril-base-cased")
        self.max_len: int = int(meta.get("max_len", 128))
        self.bio_tags: List[str] = list(meta["bio_tags"])

        config = AutoConfig.from_pretrained(self.model_dir)
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = JointModel(config, len(CATEGORIES), len(self.bio_tags))
        state = torch.load(self.model_dir / "joint_heads_and_encoder.pt", map_location="cpu", weights_only=False)
        self.model.load_state_dict(state, strict=True)
        self.model.to(self.device)
        self.model.eval()

    @torch.inference_mode()
    def predict(self, texts: List[str], batch_size: int = 16) -> List[Dict]:
        """Run batched inference and return verdict prob, category probs, and tactic spans."""
        if not texts:
            return []
        results: List[Dict] = []
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i : i + batch_size]
            enc = self.tokenizer(
                batch_texts,
                padding=True,
                truncation=True,
                max_length=self.max_len,
                return_offsets_mapping=True,
                return_tensors="pt",
            )
            offsets_batch = enc.pop("offset_mapping").tolist()
            inputs = {k: v.to(self.device) for k, v in enc.items()}
            v_logits, c_logits, t_logits = self.model(**inputs)
            v_probs = torch.softmax(v_logits, dim=-1).cpu().tolist()
            c_probs = torch.softmax(c_logits, dim=-1).cpu().tolist()
            t_preds = t_logits.argmax(dim=-1).cpu().tolist()

            for text, vp, cp, tp, offsets in zip(batch_texts, v_probs, c_probs, t_preds, offsets_batch):
                spans = decode_bio_word_spans(text, offsets, tp, self.bio_tags)
                results.append({
                    "p_scam": float(vp[1]),
                    "category_probs": {cat: float(prob) for cat, prob in zip(CATEGORIES, cp)},
                    "spans": spans,
                })
        return results
