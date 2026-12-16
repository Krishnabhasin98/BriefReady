"""Train Phase-7-compatible verifier (dl_verifier.pt) AND Quadra Multi-Task Project Net (quad_project_net.pt)."""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
import re

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from .development import PATH, reviewed
from .dl_verifier import (
    ARTIFACTS_DIR,
    FEATURE_VERSION,
    FEASIBILITY_LABELS,
    INPUT_DIM,
    LABELS,
    METRICS_PATH,
    MODEL_PATH,
    QUAD_METRICS_PATH,
    QUAD_MODEL_PATH,
    QUAD_REQ_DIM,
    BriefQuadProjectNet,
    BriefVerifierNet,
    extract_request_constraint_vector,
    observed_features,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT_DIR / "datasets" / "briefready_client_requests_dataset.jsonl"
EXPANDED_PATH = ROOT_DIR / "datasets" / "briefready_expanded_corpus.jsonl"
MINED_PATH = ROOT_DIR / "datasets" / "briefready_v3_mined_corpus.jsonl"


def records():
    return [json.loads(line) for line in DATASET_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def group(rec):
    return str(rec.get("family_id") or rec["id"])


def build_training_pairs(data=None):
    rows, labels, groups = [], [], []
    seen = {}
    for rec in records() if data is None else data:
        req, gid = rec["original_request"], group(rec)
        key = re.sub(r"\W+", "", req.casefold())
        if seen.setdefault(key, gid) != gid:
            raise ValueError("Duplicate request across groups")
        for field in ("confirmed", "unclear", "missing", "domain_suggestions_tbc"):
            for item in rec.get(field, []):
                quote = item.get("quote") if isinstance(item, dict) else None
                candidate = item.get("decision_needed", "") if isinstance(item, dict) else item
                if not (quote or candidate):
                    raise ValueError(f"Empty evidence in {gid}")
                rows.append(observed_features(req, quote, candidate))
                labels.append(LABELS.index("missing" if field == "domain_suggestions_tbc" else field))
                groups.append(gid)
    return np.stack(rows), np.asarray(labels, dtype=np.int64), groups


def train_dl_verifier(epochs: int = 12, seed: int = 42, *, corrections=(), output=None) -> dict:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    base_data = records() + list(reviewed())
    # Keep exact base split on base records + safely inject non-overlapping mined training examples
    extra_dev: list[dict] = []
    seen_norm = {re.sub(r"\W+", "", r["original_request"].casefold()) for r in base_data}
    if MINED_PATH.exists():
        for line in MINED_PATH.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                nk = re.sub(r"\W+", "", rec["original_request"].casefold())
                if nk not in seen_norm:
                    seen_norm.add(nk)
                    extra_dev.append(rec)

    data = list(base_data)
    unique_groups = sorted({group(r) for r in data})
    rng = random.Random(seed)
    train_groups = set()
    for prefix in sorted({g.rsplit("-", 1)[0] for g in unique_groups}):
        block = [g for g in unique_groups if g.rsplit("-", 1)[0] == prefix]
        rng.shuffle(block)
        train_groups.update(block[: int(len(block) * 0.8)])
    # Inject mined dev corpus & explicit corrections cleanly into training partition only (never val)
    for rec in extra_dev:
        train_groups.add(group(rec))
    data.extend(extra_dev)
    train_groups.update(group(r) for r in corrections)
    data.extend(corrections)

    X, y, groups = build_training_pairs(data)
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

    loader = DataLoader(TensorDataset(torch.from_numpy(X_train), torch.from_numpy(y_train)), batch_size=128, shuffle=True)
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
        f1s.append((2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0)
    macro_f1 = float(sum(f1s) / 3.0)

    output = output or ARTIFACTS_DIR
    weights_path = output / MODEL_PATH.name
    output.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), weights_path)

    metrics = {
        "feature_version": FEATURE_VERSION,
        "weights_sha256": hashlib.sha256(weights_path.read_bytes()).hexdigest(),
        "dataset_sha256": hashlib.sha256(DATASET_PATH.read_bytes()).hexdigest(),
        "seed": seed,
        "train_groups": sorted(train_groups),
        "validation_groups": sorted(set(groups) - train_groups),
        "model": "BriefVerifierNet + Mined Corpus (PyTorch MLP + LayerNorm)",
        "train_samples": int(len(y_train)),
        "val_samples": int(len(y_val)),
        "development_sha256": hashlib.sha256(PATH.read_bytes()).hexdigest(),
        "train_requests": sum(group(r) in train_groups for r in data),
        "val_requests": sum(group(r) not in train_groups for r in data),
        "train_accuracy": round(train_acc, 4),
        "val_accuracy": round(val_acc, 4),
        "val_macro_f1": round(macro_f1, 4),
        "epochs": epochs,
    }
    (output / METRICS_PATH.name).write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def train_quad_project_net(epochs: int = 55, seed: int = 42) -> dict:
    """Trains BriefQuadProjectNet on the 110-brief multi-domain feasibility & effort corpus."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    corpus: list[dict] = []
    for p in (DATASET_PATH, EXPED := EXPANDED_PATH):
        if p.exists():
            corpus.extend(json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip())

    # Deduplicate by normalized request
    seen = set()
    uniq: list[dict] = []
    for rec in corpus:
        nk = re.sub(r"\W+", "", rec["original_request"].casefold())
        if nk not in seen:
            seen.add(nk)
            uniq.append(rec)

    X_list, feas_y, eff_y, trap_y, gids = [], [], [], [], []
    for idx, rec in enumerate(uniq):
        req = rec["original_request"]
        xv, info = extract_request_constraint_vector(req)
        f_lbl = rec.get("feasibility_label")
        if f_lbl not in FEASIBILITY_LABELS:
            if info["contradiction_flag"] or (info["tight_budget"] and info["has_urgency"] and info["feature_hits"] >= 3):
                f_lbl = "Conflict Trap"
            elif info["feature_hits"] >= 4 or (info["has_urgency"] and info["feature_hits"] >= 2):
                f_lbl = "Stretched"
            else:
                f_lbl = "Feasible"
        lo = float(rec.get("effort_hours_low", 26 + info["feature_hits"] * 12))
        hi = float(rec.get("effort_hours_high", max(lo + 14.0, lo * 1.45)))
        rb = float(rec.get("risk_buffer_pct", 28 if f_lbl in ("Conflict Trap", "Unrealistic") else 22 if f_lbl == "Stretched" else 14))
        has_trap = 1.0 if (info["trap_count"] > 0 or rec.get("semantic_traps")) else 0.0

        X_list.append(xv)
        feas_y.append(FEASIBILITY_LABELS.index(f_lbl))
        eff_y.append([lo, hi, rb])
        trap_y.append(has_trap)
        gids.append(rec.get("id", f"q-{idx}"))

    X_arr = np.stack(X_list)
    yf_arr = np.asarray(feas_y, dtype=np.int64)
    ye_arr = np.asarray(eff_y, dtype=np.float32)
    yt_arr = np.asarray(trap_y, dtype=np.float32)

    indices = list(range(len(uniq)))
    random.Random(seed).shuffle(indices)
    split = int(len(indices) * 0.8)
    tr_idx, val_idx = indices[:split], indices[split:]

    model = BriefQuadProjectNet(input_dim=QUAD_REQ_DIM)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3.5e-3, weight_decay=2e-4)
    ce_loss = nn.CrossEntropyLoss()
    reg_loss = nn.SmoothL1Loss(beta=6.0)
    bce_loss = nn.BCEWithLogitsLoss()

    X_tr, yf_tr, ye_tr, yt_tr = torch.from_numpy(X_arr[tr_idx]), torch.from_numpy(yf_arr[tr_idx]), torch.from_numpy(ye_arr[tr_idx]), torch.from_numpy(yt_arr[tr_idx])
    X_val, yf_val, ye_val, yt_val = torch.from_numpy(X_arr[val_idx]), torch.from_numpy(yf_arr[val_idx]), torch.from_numpy(ye_arr[val_idx]), torch.from_numpy(yt_arr[val_idx])

    loader = DataLoader(TensorDataset(X_tr, yf_tr, ye_tr, yt_tr), batch_size=24, shuffle=True)
    for _ in range(epochs):
        model.train()
        for bx, bf, be, bt in loader:
            optimizer.zero_grad()
            fl, eff_p, tl = model(bx)
            loss = ce_loss(fl, bf) + 0.06 * reg_loss(eff_p, be) + 0.5 * bce_loss(tl, bt)
            loss.backward()
            optimizer.step()

    model.eval()
    with torch.no_grad():
        v_fl, v_eff, v_tl = model(X_val)
        v_fpred = torch.argmax(v_fl, dim=-1).numpy()
        feas_acc = float((v_fpred == yf_val.numpy()).mean())
        effort_mae = float(torch.abs(v_eff[:, :2] - ye_val[:, :2]).mean().item())
        trap_pred = (torch.sigmoid(v_tl).numpy() >= 0.5).astype(np.float32)
        trap_acc = float((trap_pred == yt_val.numpy()).mean())

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), QUAD_MODEL_PATH)
    qm = {
        "model": "BriefQuadProjectNet (Quadra Engine Feasibility + Effort + Trap Head)",
        "total_requests": len(uniq),
        "train_requests": len(tr_idx),
        "val_requests": len(val_idx),
        "feasibility_val_accuracy": round(feas_acc, 4),
        "effort_val_mae_hours": round(effort_mae, 2),
        "trap_head_val_accuracy": round(trap_acc, 4),
        "epochs": epochs,
    }
    QUAD_METRICS_PATH.write_text(json.dumps(qm, indent=2), encoding="utf-8")
    return qm


if __name__ == "__main__":
    dl_m = train_dl_verifier()
    q_m = train_quad_project_net()
    print(json.dumps({"dl_verifier": dl_m, "quad_project_net": q_m}, indent=2))
