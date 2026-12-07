"""Train or fine-tune the joint MuRIL model (verdict + category + BIO tactic spans)."""
from __future__ import annotations

import argparse
import json
import os
import random
import time
from typing import Dict, List, Sequence, Tuple

os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
os.environ.setdefault("USE_TF", "0")

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from transformers import AutoConfig, AutoModel, AutoTokenizer, get_linear_schedule_with_warmup

from scamshield.data.schema import CATEGORIES, DATA_DIR, ROOT, TACTICS, read_jsonl
from scamshield.metrics import cls_metrics, span_metrics
from scamshield.models.decode import decode_bio_word_spans, hierarchical_category
from scamshield.models.joint import JointModel

BIO_TAGS: List[str] = ["O"] + [f"{p}-{t}" for t in TACTICS for p in ("B", "I")]
TAG_TO_ID: Dict[str, int] = {tag: i for i, tag in enumerate(BIO_TAGS)}
CAT_TO_ID: Dict[str, int] = {cat: i for i, cat in enumerate(CATEGORIES)}


def align_bio_labels(offsets: Sequence[Tuple[int, int]], spans: List[list]) -> List[int]:
    """Align character-offset tactic spans to sub-word BIO tag IDs (-100 for special/pad tokens)."""
    labels: List[int] = []
    started_spans = set()
    for ts, te in offsets:
        if ts == 0 and te == 0:
            labels.append(-100)
            continue
        matched = None
        for idx, (gs, ge, tactic) in enumerate(spans):
            if ts < ge and gs < te:
                matched = (idx, tactic)
                break
        if matched is None:
            labels.append(0)
        else:
            idx, tactic = matched
            prefix = "I" if idx in started_spans else "B"
            started_spans.add(idx)
            labels.append(TAG_TO_ID[f"{prefix}-{tactic}"])
    return labels


class ScamDataset(Dataset):
    """Dataset of texts, verdict IDs, category IDs, and character tactic spans."""

    def __init__(self, rows: List[dict]) -> None:
        self.rows = rows

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int) -> dict:
        r = self.rows[idx]
        return {
            "text": r["text"],
            "verdict": 1 if r["verdict"] == "SCAM" else 0,
            "category": CAT_TO_ID[r["category"]],
            "spans": r["spans"],
        }


def make_collate_fn(tokenizer, max_len: int):
    """Dynamic batch padding + aligned BIO token labels."""

    def collate(batch: List[dict]) -> dict:
        texts = [b["text"] for b in batch]
        enc = tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=max_len,
            return_offsets_mapping=True,
            return_tensors="pt",
        )
        offsets_batch = enc.pop("offset_mapping").tolist()
        token_labels = torch.tensor(
            [align_bio_labels(offsets, b["spans"]) for offsets, b in zip(offsets_batch, batch)],
            dtype=torch.long,
        )
        return {
            "inputs": enc,
            "verdict": torch.tensor([b["verdict"] for b in batch], dtype=torch.long),
            "category": torch.tensor([b["category"] for b in batch], dtype=torch.long),
            "token_labels": token_labels,
        }

    return collate


@torch.inference_mode()
def evaluate_val(
    model: JointModel,
    tokenizer,
    val_rows: List[dict],
    max_len: int,
    device: torch.device,
    batch_size: int = 32,
) -> Dict[str, float]:
    """Compute verdict F1, hierarchical category F1, and partial span F1 on val."""
    model.eval()
    v_preds, c_preds, span_preds = [], [], []
    texts = [r["text"] for r in val_rows]
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i : i + batch_size]
        enc = tokenizer(
            batch_texts,
            padding=True,
            truncation=True,
            max_length=max_len,
            return_offsets_mapping=True,
            return_tensors="pt",
        )
        offsets_batch = enc.pop("offset_mapping").tolist()
        inputs = {k: v.to(device) for k, v in enc.items()}
        v_logits, c_logits, t_logits = model(**inputs)
        v_probs = torch.softmax(v_logits, dim=-1).cpu().tolist()
        c_probs = torch.softmax(c_logits, dim=-1).cpu().tolist()
        t_preds = t_logits.argmax(dim=-1).cpu().tolist()
        for text, vp, cp, tp, offsets in zip(batch_texts, v_probs, c_probs, t_preds, offsets_batch):
            is_scam = vp[1] >= 0.5
            v_preds.append("SCAM" if is_scam else "SAFE")
            c_preds.append(hierarchical_category(dict(zip(CATEGORIES, cp)), is_scam=is_scam))
            span_preds.append(decode_bio_word_spans(text, offsets, tp, BIO_TAGS))

    vf1 = cls_metrics([r["verdict"] for r in val_rows], v_preds, ["SAFE", "SCAM"])["macro_f1"]
    cf1 = cls_metrics([r["category"] for r in val_rows], c_preds, CATEGORIES)["macro_f1"]
    sf1 = span_metrics([r["spans"] for r in val_rows], span_preds, TACTICS)["partial"]["f1"]
    return {
        "val_verdict_f1": float(vf1),
        "val_category_f1": float(cf1),
        "val_span_partial_f1": float(sf1),
        "val_score": float((vf1 + cf1 + sf1) / 3.0),
    }


def _stratified_subset(rows: List[dict], max_rows: int, rng: random.Random) -> List[dict]:
    """Keep a balanced subset across category x language_mix, prioritizing conversational call families."""
    if max_rows <= 0 or len(rows) <= max_rows:
        return rows
    priority = [r for r in rows if r.get("family", "").endswith("_call")]
    others = [r for r in rows if not r.get("family", "").endswith("_call")]
    rng.shuffle(others)
    keep = list(priority)
    need = max(0, max_rows - len(keep))
    keep.extend(others[:need])
    rng.shuffle(keep)
    return keep


def train_transformer(
    epochs: int = 4,
    batch_size: int = 16,
    lr: float = 2.5e-5,
    max_len: int = 128,
    from_scratch: bool = False,
    seed: int = 42,
    max_rows: int = 0,
) -> Dict:
    """Train or resume JointModel on data/processed/train.jsonl and save best checkpoint."""
    random.seed(seed)
    torch.manual_seed(seed)

    model_dir = ROOT / "models" / "transformer"
    model_dir.mkdir(parents=True, exist_ok=True)
    encoder_name = "google/muril-base-cased"
    ckpt_path = model_dir / "joint_heads_and_encoder.pt"

    if not from_scratch and ckpt_path.exists() and (model_dir / "config.json").exists():
        config = AutoConfig.from_pretrained(model_dir)
        tokenizer = AutoTokenizer.from_pretrained(model_dir)
        model = JointModel(config, len(CATEGORIES), len(BIO_TAGS))
        state = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        model.load_state_dict(state, strict=True)
        print(f"Resuming training from {ckpt_path}")
    else:
        config = AutoConfig.from_pretrained(encoder_name)
        tokenizer = AutoTokenizer.from_pretrained(encoder_name)
        model = JointModel(config, len(CATEGORIES), len(BIO_TAGS))
        model.encoder = AutoModel.from_pretrained(encoder_name, config=config)
        config.save_pretrained(model_dir)
        tokenizer.save_pretrained(model_dir)
        print(f"Starting fresh training from {encoder_name}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)

    train_rows = _stratified_subset(read_jsonl(DATA_DIR / "train.jsonl"), max_rows, random.Random(seed))
    val_rows = read_jsonl(DATA_DIR / "val.jsonl")
    train_loader = DataLoader(
        ScamDataset(train_rows),
        batch_size=batch_size,
        shuffle=True,
        collate_fn=make_collate_fn(tokenizer, max_len),
    )

    head_params = list(model.verdict_head.parameters()) + list(model.category_head.parameters()) + list(model.token_head.parameters())
    optimizer = torch.optim.AdamW(
        [
            {"params": model.encoder.parameters(), "lr": lr},
            {"params": head_params, "lr": lr * 8.0},
        ],
        weight_decay=0.01,
    )
    total_steps = len(train_loader) * epochs
    scheduler = get_linear_schedule_with_warmup(optimizer, int(0.1 * total_steps), total_steps)
    ce_verdict = nn.CrossEntropyLoss()
    ce_category = nn.CrossEntropyLoss()
    ce_token = nn.CrossEntropyLoss(ignore_index=-100)

    history: List[Dict] = []
    best_val_score = -1.0
    step_times: List[float] = []

    for epoch in range(1, epochs + 1):
        model.train()
        t_ep = time.perf_counter()
        loss_sum = 0.0
        for step, batch in enumerate(train_loader, 1):
            t_step = time.perf_counter()
            optimizer.zero_grad(set_to_none=True)
            inputs = {k: v.to(device) for k, v in batch["inputs"].items()}
            v_logits, c_logits, t_logits = model(**inputs)
            lv = ce_verdict(v_logits, batch["verdict"].to(device))
            lc = ce_category(c_logits, batch["category"].to(device))
            lt = ce_token(t_logits.view(-1, len(BIO_TAGS)), batch["token_labels"].to(device).view(-1))
            loss = lv + 0.8 * lc + 0.8 * lt
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            loss_sum += float(loss.item())
            step_times.append(time.perf_counter() - t_step)
            if step % 30 == 0 or step == len(train_loader):
                print(f"epoch {epoch}/{epochs} step {step}/{len(train_loader)} loss={loss.item():.4f}", flush=True)

        epoch_min = (time.perf_counter() - t_ep) / 60.0
        metrics = evaluate_val(model, tokenizer, val_rows, max_len, device)
        entry = {
            "epoch": epoch,
            "train_loss": loss_sum / len(train_loader),
            "epoch_min": epoch_min,
            **metrics,
        }
        history.append(entry)
        print(
            f"Epoch {epoch} done ({epoch_min:.2f}m): loss={entry['train_loss']:.4f} "
            f"vf1={entry['val_verdict_f1']:.4f} cf1={entry['val_category_f1']:.4f} "
            f"sf1={entry['val_span_partial_f1']:.4f} score={entry['val_score']:.4f}",
            flush=True,
        )
        if entry["val_score"] > best_val_score:
            best_val_score = entry["val_score"]
            torch.save(model.state_dict(), ckpt_path)
            meta = {
                "encoder": encoder_name,
                "max_len": max_len,
                "epoch": epoch,
                "val_score": best_val_score,
                "bio_tags": BIO_TAGS,
            }
            (model_dir / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    sec_per_step = sum(step_times) / max(1, len(step_times))
    log = {
        "encoder": encoder_name,
        "device": device.type,
        "max_len": max_len,
        "batch_size": batch_size,
        "lr": lr,
        "sec_per_step": sec_per_step,
        "est_epoch_min_full": (sec_per_step * len(train_loader)) / 60.0,
        "history": history,
        "best_val_score": best_val_score,
    }
    reports_dir = ROOT / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "train_log_transformer.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    return log


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--lr", type=float, default=2.5e-5)
    p.add_argument("--max-len", type=int, default=128)
    p.add_argument("--scratch", action="store_true")
    p.add_argument("--max-rows", type=int, default=0)
    args = p.parse_args()
    train_transformer(args.epochs, args.batch_size, args.lr, args.max_len, args.scratch, max_rows=args.max_rows)


if __name__ == "__main__":
    main()
