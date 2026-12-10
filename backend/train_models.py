"""
Training pipeline for BriefReady's PyTorch Basic DL Verifier Engine (BriefVerifierNet).

Trains directly on datasets/briefready_client_requests_dataset.jsonl + adversarial
hallucination negatives so the DL Verifier learns to distinguish quote-backed facts
from vague wording and unmentioned/scraped domain suggestions.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from .dl_verifier import (
    ARTIFACTS_DIR,
    INPUT_DIM,
    LABELS,
    METRICS_PATH,
    MODEL_PATH,
    BriefVerifierNet,
    encode_pair_features,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT_DIR / "datasets" / "briefready_client_requests_dataset.jsonl"
BENCHMARKS_PATH = ROOT_DIR / "datasets" / "briefready_domain_benchmarks.json"


def build_training_pairs() -> tuple[np.ndarray, np.ndarray, list[str]]:
    records = [json.loads(line) for line in DATASET_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    benchmarks = json.loads(BENCHMARKS_PATH.read_text(encoding="utf-8")) if BENCHMARKS_PATH.exists() else []
    all_possible_features = [f for b in benchmarks for f in b.get("common_features", [])]

    X_list: list[np.ndarray] = []
    y_list: list[int] = []
    group_ids: list[str] = []

    for rec in records:
        req = rec["original_request"]
        rid = rec["id"]

        for c in rec.get("confirmed", []):
            cand_text = f"{c['point']} {c['quote']}"
            X_list.append(encode_pair_features(req, cand_text, c["quote"], False, False, "exclusion" in c["point"].lower(), False, True))
            y_list.append(0)
            group_ids.append(rid)

        for u in rec.get("unclear", []):
            cand_text = f"{u['vague_phrase']} {u['quote']}"
            is_h = any(h in u["quote"].lower() for h in ("maybe", "probably", "around", "roughly"))
            X_list.append(encode_pair_features(req, cand_text, u["quote"], True, is_h, False, False, False))
            y_list.append(1)
            group_ids.append(rid)

        for m in rec.get("missing", []):
            X_list.append(encode_pair_features(req, m["decision_needed"], None, False, False, False, False, False))
            y_list.append(2)
            group_ids.append(rid)

        for dom_sugg in rec.get("domain_suggestions_tbc", []):
            X_list.append(encode_pair_features(req, dom_sugg, None, False, False, False, True, False))
            y_list.append(2)
            group_ids.append(rid)

        req_low = req.lower()
        unmentioned = [feat for feat in all_possible_features if feat.lower().split()[0] not in req_low]
        for feat in unmentioned[:3]:
            X_list.append(encode_pair_features(req, f"Domain suggestion: {feat}", None, False, False, False, True, False))
            y_list.append(2)
            group_ids.append(rid)

    return np.stack(X_list), np.array(y_list, dtype=np.int64), group_ids


def train_dl_verifier(epochs: int = 45, seed: int = 42) -> dict:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    X, y, groups = build_training_pairs()
    unique_groups = sorted(set(groups))
    rng = random.Random(seed)
    rng.shuffle(unique_groups)

    split_idx = max(1, int(len(unique_groups) * 0.8))
    train_groups = set(unique_groups[:split_idx])
    train_mask = np.array([g in train_groups for g in groups])
    val_mask = ~train_mask

    X_train, y_train = X[train_mask], y[train_mask]
    X_val, y_val = X[val_mask], y[val_mask]

    model = BriefVerifierNet(input_dim=INPUT_DIM, num_classes=len(LABELS))
    counts = np.bincount(y_train, minlength=3).astype(np.float32)
    weights = torch.tensor(counts.sum() / np.maximum(counts, 1.0), dtype=torch.float32)
    weights = weights / weights.mean()

    criterion = nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2.5e-3, weight_decay=1e-4)

    loader = DataLoader(
        TensorDataset(torch.from_numpy(X_train), torch.from_numpy(y_train)),
        batch_size=32,
        shuffle=True,
    )

    for _ in range(epochs):
        model.train()
        for bx, by in loader:
            optimizer.zero_grad()
            loss = criterion(model(bx), by)
            loss.backward()
            optimizer.step()

    model.eval()
    with torch.no_grad():
        val_logits = model(torch.from_numpy(X_val))
        val_preds = torch.argmax(val_logits, dim=-1).numpy()
        train_logits = model(torch.from_numpy(X_train))
        train_preds = torch.argmax(train_logits, dim=-1).numpy()

    val_acc = float((val_preds == y_val).mean())
    train_acc = float((train_preds == y_train).mean())

    f1s = []
    for cls_idx in range(3):
        tp = int(((val_preds == cls_idx) & (y_val == cls_idx)).sum())
        fp = int(((val_preds == cls_idx) & (y_val != cls_idx)).sum())
        fn = int(((val_preds != cls_idx) & (y_val == cls_idx)).sum())
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        f1s.append(f1)
    macro_f1 = float(sum(f1s) / 3.0)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), MODEL_PATH)

    metrics = {
        "model": "BriefVerifierNet (PyTorch MLP + LayerNorm)",
        "train_samples": int(len(y_train)),
        "val_samples": int(len(y_val)),
        "train_requests": len(train_groups),
        "val_requests": len(unique_groups) - len(train_groups),
        "train_accuracy": round(train_acc, 4),
        "val_accuracy": round(val_acc, 4),
        "val_macro_f1": round(macro_f1, 4),
        "epochs": epochs,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    print(json.dumps(train_dl_verifier(), indent=2))
