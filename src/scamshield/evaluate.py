"""M4 evaluation: baseline vs transformer on the template test set and the hand-written test set.

Run: python -m scamshield.evaluate   -> reports/RESULTS.md, reports/figures/*.png, reports/metrics_eval.json
"""
from __future__ import annotations

import json
import statistics
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .data.schema import CATEGORIES, DATA_DIR, ROOT, TACTICS, read_jsonl  # noqa: E402
from .metrics import cls_metrics, span_metrics  # noqa: E402
from .models.decode import hierarchical_category  # noqa: E402
from .pipeline import ScamShield, fuse, merge_spans  # noqa: E402
from .tactics.rules import detect_tactics  # noqa: E402

REPORTS = ROOT / "reports"
FIG = REPORTS / "figures"
TEST_SETS = {"test": "Template test (unseen families)", "hand_test": "Hand-written test"}
NOTES_FILE = REPORTS / "error_notes.json"


def baseline_preds(models, texts: List[str]) -> List[Dict]:
    v, c = models["verdict"], models["category"]
    pv = v.predict_proba(texts)[:, list(v.classes_).index("SCAM")]
    pc = c.predict_proba(texts)
    return [{"p_scam": float(p), "category_probs": dict(zip(c.classes_, map(float, row))), "spans": []}
            for p, row in zip(pv, pc)]


def to_labels(preds: List[Dict], rule_spans: List[List[list]]) -> Dict[str, list]:
    """Model-only labels (threshold 0.5) and full-pipeline labels (fusion; SUSPICIOUS counts as flagged)."""
    out = defaultdict(list)
    for p, rs in zip(preds, rule_spans):
        is_scam = p["p_scam"] >= 0.5
        out["verdict"].append("SCAM" if is_scam else "SAFE")
        out["category"].append(hierarchical_category(p["category_probs"], is_scam))
        spans = merge_spans(p["spans"], rs)
        fused = fuse(p["p_scam"], [s[2] for s in spans])
        out["fused3"].append(fused)
        out["fused_bin"].append("SAFE" if fused == "SAFE" else "SCAM")
        out["spans_model"].append(p["spans"])
        out["spans_hybrid"].append(spans)
    return out


def plot_cm(m: Dict, title: str, path: Path) -> None:
    labels, cm = m["labels"], m["confusion"]
    n = len(labels)
    fig, ax = plt.subplots(figsize=(1.1 + 0.62 * n, 0.9 + 0.55 * n))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(n)); ax.set_yticks(range(n))
    short = [l.replace("_", "\n") if n > 3 else l for l in labels]
    ax.set_xticklabels(short, rotation=90 if n > 3 else 0, fontsize=7); ax.set_yticklabels(short, fontsize=7)
    mx = max(max(r) for r in cm) or 1
    for i in range(n):
        for j in range(n):
            ax.text(j, i, cm[i][j], ha="center", va="center", fontsize=7, color="white" if cm[i][j] > mx / 2 else "black")
    ax.set_xlabel("predicted"); ax.set_ylabel("gold"); ax.set_title(title, fontsize=9)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def plot_lang(breakdown: Dict, path: Path) -> None:
    systems = list(breakdown)
    langs = sorted({l for s in systems for l in breakdown[s]})
    fig, ax = plt.subplots(figsize=(8, 3.6))
    w = 0.8 / len(systems)
    for k, s in enumerate(systems):
        ax.bar([i + k * w for i in range(len(langs))], [breakdown[s].get(l, {}).get("verdict_macro_f1", 0) for l in langs],
               width=w, label=s)
    ax.set_xticks([i + w * (len(systems) - 1) / 2 for i in range(len(langs))]); ax.set_xticklabels(langs, fontsize=8)
    ax.set_ylim(0, 1.05); ax.set_ylabel("verdict macro-F1"); ax.legend(fontsize=7); ax.set_title("Verdict macro-F1 by language mix (hand-written test)", fontsize=9)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def reason_for(r: Dict, pv: str, pc: str, rule_spans: List[list]) -> str:
    """Heuristic first-pass reason; overridden by reports/error_notes.json when present."""
    cues = sorted({s[2] for s in rule_spans})
    bits = []
    if r["verdict"] == "SAFE" and pv == "SCAM":
        bits.append("legitimate text contains scam-like cue words" + (f" ({', '.join(c.lower() for c in cues)})" if cues else " (police/bank/OTP/payment vocabulary)"))
    elif r["verdict"] == "SCAM" and pv == "SAFE":
        bits.append("scam with few explicit cues the model saw in training" + (f"; rules still found {', '.join(c.lower() for c in cues)}" if cues else ""))
    else:
        bits.append(f"category confusion: {r['category']} vs {pc} share cues (" + (", ".join(c.lower() for c in cues) or "none") + ")")
    if r.get("noise"):
        bits.append("noisy text: " + "/".join(r["noise"]))
    if r["language_mix"] in ("hindi_devanagari", "kannada_script"):
        bits.append("native script (small share of training data)")
    return "; ".join(bits)


def latency(fn, texts: List[str]) -> Dict[str, float]:
    times = []
    for t in texts:
        t0 = time.perf_counter(); fn(t); times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    return {"mean_ms": statistics.mean(times), "p50_ms": times[len(times) // 2], "p95_ms": times[int(len(times) * 0.95) - 1]}


def fmt(x: float) -> str:
    return f"{x:.3f}"


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    data = {k: read_jsonl(DATA_DIR / f"{k}.jsonl") for k in TEST_SETS}
    baseline = joblib.load(ROOT / "models" / "baseline.joblib")
    shield = ScamShield()
    systems: Dict[str, callable] = {"TF-IDF+LR": lambda texts: baseline_preds(baseline, texts)}
    tname = None
    if shield.transformer is not None:
        tname = f"{shield.transformer.name.split('/')[-1]} (joint)"
        systems[tname] = lambda texts: shield.transformer.predict(texts)
    res: Dict = {"systems": list(systems), "sets": {}}
    errors_pool: List[Dict] = []
    for key, rows in data.items():
        texts = [r["text"] for r in rows]
        rule_spans = [[s.as_list() for s in detect_tactics(t)] for t in texts]
        gold_v = [r["verdict"] for r in rows]; gold_c = [r["category"] for r in rows]; gold_s = [r["spans"] for r in rows]
        sres: Dict = {"n": len(rows), "cls": {}, "spans": {}, "by_lang": {}}
        sres["spans"]["Rules (regex lexicon)"] = span_metrics(gold_s, rule_spans, TACTICS)
        for sname, fn in systems.items():
            preds = fn(texts)
            lab = to_labels(preds, rule_spans)
            sres["cls"][sname] = {
                "verdict": cls_metrics(gold_v, lab["verdict"], ["SAFE", "SCAM"]),
                "category": cls_metrics(gold_c, lab["category"], CATEGORIES),
                "pipeline_flagged": cls_metrics(gold_v, lab["fused_bin"], ["SAFE", "SCAM"]),
                "pipeline_3way_counts": {v: lab["fused3"].count(v) for v in ["SAFE", "SUSPICIOUS", "SCAM"]},
            }
            if sname == tname:
                sres["spans"]["MuRIL token classifier"] = span_metrics(gold_s, lab["spans_model"], TACTICS)
                sres["spans"]["Hybrid (MuRIL + rules)"] = span_metrics(gold_s, lab["spans_hybrid"], TACTICS)
            # language breakdown
            bl = {}
            for lang in sorted({r["language_mix"] for r in rows}):
                idx = [i for i, r in enumerate(rows) if r["language_mix"] == lang]
                gv = [gold_v[i] for i in idx]; pvv = [lab["verdict"][i] for i in idx]
                gc = [gold_c[i] for i in idx]; pcc = [lab["category"][i] for i in idx]
                bl[lang] = {"n": len(idx), "verdict_acc": cls_metrics(gv, pvv, ["SAFE", "SCAM"])["accuracy"],
                            "verdict_macro_f1": cls_metrics(gv, pvv, ["SAFE", "SCAM"])["macro_f1"],
                            "category_macro_f1": cls_metrics(gc, pcc, CATEGORIES)["macro_f1"]}
            sres["by_lang"][sname] = bl
            safe_name = sname.split(" ")[0].replace("+", "_").replace("-", "_").lower()
            plot_cm(sres["cls"][sname]["verdict"], f"Verdict - {sname} - {key}", FIG / f"cm_verdict_{safe_name}_{key}.png")
            plot_cm(sres["cls"][sname]["category"], f"Category - {sname} - {key}", FIG / f"cm_category_{safe_name}_{key}.png")
            if sname == (tname or "TF-IDF+LR"):
                for i, r in enumerate(rows):
                    if lab["verdict"][i] != r["verdict"] or lab["category"][i] != r["category"]:
                        errors_pool.append({"set": key, "id": r["id"], "text": r["text"], "language_mix": r["language_mix"],
                                            "gold": f"{r['verdict']}/{r['category']}",
                                            "pred": f"{lab['verdict'][i]}/{lab['category'][i]}",
                                            "p_scam": round(preds[i]["p_scam"], 3), "fused": lab["fused3"][i],
                                            "verdict_error": lab["verdict"][i] != r["verdict"],
                                            "reason": reason_for(r, lab["verdict"][i], lab["category"][i], rule_spans[i])})
        res["sets"][key] = sres
    if "hand_test" in res["sets"]:
        plot_lang(res["sets"]["hand_test"]["by_lang"], FIG / "lang_breakdown_hand_test.png")
    # latency on CPU (single-message calls)
    sample = [r["text"] for r in data["hand_test"][:100]]
    lat = {"TF-IDF+LR": latency(lambda t: baseline_preds(baseline, [t]), sample),
           "Rules": latency(lambda t: detect_tactics(t), sample)}
    if tname:
        lat[tname] = latency(lambda t: shield.transformer.predict([t]), sample)
    lat["Full pipeline (" + shield.model_used + ")"] = latency(lambda t: shield.analyze(t), sample)
    res["latency"] = lat
    # error analysis: 15 examples, verdict errors first, balanced across sets
    notes = json.loads(NOTES_FILE.read_text(encoding="utf-8")) if NOTES_FILE.exists() else {}
    errors_pool.sort(key=lambda e: (not e["verdict_error"], e["set"] != "hand_test", e["id"]))
    picked = [e for e in errors_pool if e["set"] == "hand_test"][:10]
    picked += [e for e in errors_pool if e["set"] == "test" and e["verdict_error"]][:3]
    picked += [e for e in errors_pool if e["set"] == "test" and not e["verdict_error"]][:15 - len(picked)]
    for e in picked:
        if e["id"] in notes:
            e["reason"] = notes[e["id"]]
    res["errors"] = picked
    res["n_errors_total"] = {k: sum(1 for e in errors_pool if e["set"] == k) for k in TEST_SETS}
    (REPORTS / "metrics_eval.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    write_results_md(res, tname)
    print("wrote reports/RESULTS.md")


def write_results_md(res: Dict, tname: Optional[str]) -> None:
    L: List[str] = ["# ScamShield — Results", "",
                    "All numbers below are produced by `python -m scamshield.evaluate` (also `make eval`) on this machine "
                    "(CPU only). The dataset is **synthetic**; see `data/DATASET_CARD.md` for limitations.", "",
                    "* **Template test**: examples generated from template *families never seen in training* "
                    "(whole scenarios held out).",
                    "* **Hand-written test**: 318 independently hand-written messages, never augmented.",
                    "* *Model-only* verdict uses P(scam) >= 0.5. *Pipeline (flagged)* uses the fusion rule "
                    "(model probability + tactic count) and counts SUSPICIOUS and SCAM as flagged.",
                    "* Category uses hierarchical decoding (best scam category when the verdict is SCAM).", ""]
    L += ["## 1. Verdict and category", ""]
    L += ["| Test set | System | Verdict acc | Verdict macro-F1 | Pipeline flagged acc | Pipeline flagged macro-F1 | Category acc | Category macro-F1 |",
          "|---|---|---|---|---|---|---|---|"]
    for key, s in res["sets"].items():
        for sname, m in s["cls"].items():
            L.append(f"| {TEST_SETS[key]} (n={s['n']}) | {sname} | {fmt(m['verdict']['accuracy'])} | {fmt(m['verdict']['macro_f1'])} | "
                     f"{fmt(m['pipeline_flagged']['accuracy'])} | {fmt(m['pipeline_flagged']['macro_f1'])} | "
                     f"{fmt(m['category']['accuracy'])} | {fmt(m['category']['macro_f1'])} |")
    L += ["", "Pipeline 3-way verdict counts (SAFE / SUSPICIOUS / SCAM):", ""]
    for key, s in res["sets"].items():
        for sname, m in s["cls"].items():
            c = m["pipeline_3way_counts"]
            L.append(f"* {TEST_SETS[key]} — {sname}: {c['SAFE']} / {c['SUSPICIOUS']} / {c['SCAM']}")
    L += ["", "### Per-class category F1", ""]
    for key, s in res["sets"].items():
        names = list(s["cls"])
        L += [f"**{TEST_SETS[key]}**", "", "| Category | support | " + " | ".join(f"{n} P / R / F1" for n in names) + " |",
              "|---|---|" + "---|" * len(names)]
        for c in CATEGORIES:
            pcs = [s["cls"][n]["category"]["per_class"].get(c) for n in names]
            if not pcs[0] or not pcs[0].get("support"):
                continue
            L.append(f"| {c} | {int(pcs[0]['support'])} | " + " | ".join(
                f"{fmt(p['precision'])} / {fmt(p['recall'])} / {fmt(p['f1-score'])}" for p in pcs) + " |")
        L.append("")
    L += ["### Confusion matrices", ""]
    for key in res["sets"]:
        for sname in res["sets"][key]["cls"]:
            sn = sname.split(" ")[0].replace("+", "_").replace("-", "_").lower()
            L.append(f"* {TEST_SETS[key]} — {sname}: [verdict](figures/cm_verdict_{sn}_{key}.png), [category](figures/cm_category_{sn}_{key}.png)")
    first = next(iter(res["sets"]["hand_test"]["cls"]))
    last = list(res["sets"]["hand_test"]["cls"])[-1]
    sn = last.split(" ")[0].replace("+", "_").replace("-", "_").lower()
    L += ["", f"![category confusion, hand-written test, {last}](figures/cm_category_{sn}_hand_test.png)", ""]
    L += ["## 2. Tactic spans", "",
          "Exact = same start, end and label. Partial = same label and any character overlap.", "",
          "| Test set | Detector | Exact P | Exact R | Exact F1 | Partial P | Partial R | Partial F1 |", "|---|---|---|---|---|---|---|---|"]
    for key, s in res["sets"].items():
        for d, m in s["spans"].items():
            L.append(f"| {TEST_SETS[key]} | {d} | {fmt(m['exact']['precision'])} | {fmt(m['exact']['recall'])} | {fmt(m['exact']['f1'])} | "
                     f"{fmt(m['partial']['precision'])} | {fmt(m['partial']['recall'])} | {fmt(m['partial']['f1'])} |")
    L += ["", "### Per-tactic partial F1 (hand-written test)", "", "| Tactic | support | " + " | ".join(res["sets"]["hand_test"]["spans"]) + " |",
          "|---|---|" + "---|" * len(res["sets"]["hand_test"]["spans"])]
    for t in TACTICS:
        ms = [m["per_tactic_partial"][t] for m in res["sets"]["hand_test"]["spans"].values()]
        L.append(f"| {t} | {ms[0]['support']} | " + " | ".join(fmt(m["f1"]) for m in ms) + " |")
    L += ["", "## 3. Results by language mix", ""]
    for key, s in res["sets"].items():
        L += [f"**{TEST_SETS[key]}**", "", "| System | Language mix | n | Verdict acc | Verdict macro-F1 | Category macro-F1 |", "|---|---|---|---|---|---|"]
        for sname, bl in s["by_lang"].items():
            for lang, m in bl.items():
                L.append(f"| {sname} | {lang} | {m['n']} | {fmt(m['verdict_acc'])} | {fmt(m['verdict_macro_f1'])} | {fmt(m['category_macro_f1'])} |")
        L.append("")
    L += ["![language breakdown](figures/lang_breakdown_hand_test.png)", ""]
    L += ["## 4. Error analysis", "",
          f"Errors of the primary system ({tname or 'TF-IDF+LR'}, model-only labels): "
          f"{res['n_errors_total'].get('hand_test', 0)} on the hand-written test, {res['n_errors_total'].get('test', 0)} on the template test. "
          "15 examples below (verdict errors first). `fused` is the final pipeline verdict after the fusion rule.", "",
          "| # | Set | Lang | Text | Gold | Predicted | P(scam) | fused | Reason |", "|---|---|---|---|---|---|---|---|---|"]
    for i, e in enumerate(res["errors"], 1):
        txt = e["text"].replace("|", "/").replace("\n", " ")
        txt = txt if len(txt) < 160 else txt[:157] + "..."
        L.append(f"| {i} | {e['set']} | {e['language_mix']} | {txt} | {e['gold']} | {e['pred']} | {e['p_scam']} | {e['fused']} | {e['reason']} |")
    L += ["", "## 5. Latency (CPU, single message, 100 hand-written messages)", "", "| Component | mean ms | p50 ms | p95 ms |", "|---|---|---|---|"]
    for k, v in res["latency"].items():
        L.append(f"| {k} | {v['mean_ms']:.1f} | {v['p50_ms']:.1f} | {v['p95_ms']:.1f} |")
    tl = REPORTS / "train_log_transformer.json"
    if tl.exists():
        log = json.loads(tl.read_text(encoding="utf-8"))
        L += ["", "## 6. Transformer training log", "",
              f"Encoder `{log['encoder']}`, device {log['device']}, max_len {log['max_len']}, batch {log['batch_size']}, lr {log['lr']}, "
              f"{log['sec_per_step']:.2f} s/step at probe time" + (f", train subsampled to {log['subsampled_to']}" if log.get("subsampled_to") else "") + ".", "",
              "| Epoch | train loss | minutes | val verdict F1 | val category F1 | val span partial F1 |", "|---|---|---|---|---|---|"]
        for h in log["history"]:
            L.append(f"| {h['epoch']} | {h['train_loss']:.3f} | {h['epoch_min']:.1f} | {fmt(h['val_verdict_f1'])} | {fmt(h['val_category_f1'])} | {fmt(h['val_span_partial_f1'])} |")
    bm = REPORTS / "metrics_baseline.json"
    L += ["", "Raw metrics: `reports/metrics_eval.json`, `reports/metrics_baseline.json` (includes val and flat-category scores)."]
    (REPORTS / "RESULTS.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
