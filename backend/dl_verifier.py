from __future__ import annotations

import hashlib
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import numpy as np
import torch
import torch.nn as nn

from .extractor import CandidateExtraction, HEDGE_CUE_RE, NEGATION_CUE_RE, VAGUE_RULES
from .scope_signals import HEDGE, SUBJECTIVE, conflict

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT_DIR / "backend" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "dl_verifier.pt"
METRICS_PATH = ARTIFACTS_DIR / "dl_metrics.json"
QUAD_MODEL_PATH = ARTIFACTS_DIR / "quad_project_net.pt"
QUAD_METRICS_PATH = ARTIFACTS_DIR / "quad_metrics.json"

LABELS = ["confirmed", "unclear", "missing"]
FEASIBILITY_LABELS = ["Feasible", "Stretched", "Unrealistic", "Conflict Trap"]

HASH_DIM = 96
STRUCT_DIM = 8
INPUT_DIM = HASH_DIM * 4 + STRUCT_DIM
QUAD_STRUCT_DIM = 16
QUAD_REQ_DIM = HASH_DIM + QUAD_STRUCT_DIM
FEATURE_VERSION = "text-v3"

_SEMANTIC_TRAP_RE = re.compile(
    r"\b(maybe|probably|might|could add|later|phase 2|after beta|mid-sprint|after demo|"
    r"similar to|like (?:uber|airbnb|amazon|duolingo|zomato)|etc|standard features|"
    r"sort out|finalize later|jaldi|budget tight|tight budget|nominal|not spending|"
    r"we are debating|could we stay near|would be nice)\b",
    re.I,
)
_URGENCY_RE = re.compile(
    r"\b(asap|immediately|urgently|urgent|jaldi|right away|fast turnaround|"
    r"next friday|by monday|this week|before weekend|[1-9]\s*days?|1[0-4]\s*days?|2\s*weeks?)\b",
    re.I,
)
_FEATURE_DENSITY_RE = re.compile(
    r"\b(auth|login|sign ?up|rbac|role|pay|stripe|razorpay|escrow|kyc|checkout|cart|"
    r"booking|appointment|calendar|ai|llm|chatbot|rag|ocr|gps|live map|chat|in-app chat|"
    r"admin|dashboard|cms|analytics|subscription|webhook|multi-vendor|video call|live tracking)\b",
    re.I,
)
_SIMPLICITY_RE = re.compile(r"\b(simple|1-page|single-page|one[- ]pager|very lightweight|minimal|just basic)\b", re.I)
_COMPLEX_ARCH_RE = re.compile(r"\b(marketplace|multi[- ]?vendor|two[- ]?sided|uber|airbnb|amazon|fintech|hipaa|saas|ios and android|native)\b", re.I)
_AI_PAY_MOBILE_RE = re.compile(r"\b(ai|llm|chatbot|rag|ocr|stripe|razorpay|escrow|checkout|ios app|android app|mobile app)\b", re.I)


def _hash_text_vector(text: str, dim: int = HASH_DIM) -> np.ndarray:
    vec = np.zeros(dim, dtype=np.float32)
    clean = re.sub(r"[^a-z0-9\s$₹]", " ", text.lower())
    tokens = clean.split()
    grams: list[str] = list(tokens)
    for i in range(len(tokens) - 1):
        grams.append(f"{tokens[i]}_{tokens[i + 1]}")
    for tok in tokens:
        if len(tok) >= 4:
            for j in range(len(tok) - 2):
                grams.append(f"c:{tok[j:j + 3]}")
    for g in grams:
        digest = hashlib.blake2b(g.encode("utf-8"), digest_size=4).digest()
        h = int.from_bytes(digest, "little")
        idx = h % dim
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[idx] += sign
    norm = float(np.linalg.norm(vec))
    if norm > 1e-8:
        vec /= norm
    return vec


def encode_pair_features(
    request_text: str,
    candidate_text: str,
    quote: str | None,
    has_vague: bool,
    has_hedge: bool,
    is_negated: bool,
    is_domain_benchmark: bool,
    has_concrete_value: bool,
) -> np.ndarray:
    u = _hash_text_vector(request_text, HASH_DIM)
    v = _hash_text_vector(candidate_text, HASH_DIM)
    diff = np.abs(u - v)
    prod = u * v

    req_low = request_text.lower()
    quote_exact = 1.0 if (quote and quote.lower() in req_low) else 0.0

    req_toks = set(re.findall(r"[a-z0-9$]+", req_low))
    cand_toks = set(re.findall(r"[a-z0-9$]+", candidate_text.lower()))
    jaccard = float(len(req_toks & cand_toks)) / float(max(1, len(cand_toks)))
    rel_len = min(1.0, float(len(candidate_text)) / float(max(10, len(request_text))))

    struct = np.array(
        [
            quote_exact,
            jaccard,
            1.0 if has_vague else 0.0,
            1.0 if has_hedge else 0.0,
            1.0 if is_negated else 0.0,
            1.0 if is_domain_benchmark else 0.0,
            1.0 if has_concrete_value else 0.0,
            rel_len,
        ],
        dtype=np.float32,
    )
    return np.concatenate([u, v, diff, prod, struct], axis=0)


def observed_features(request: str, quote: str | None, candidate: str) -> np.ndarray:
    """Use evidence text, never annotations, extractor status or a status-bearing title."""
    text = quote or re.sub(r"^Missing:\s*", "", candidate, flags=re.I)
    return encode_pair_features(
        request, text, quote,
        bool(SUBJECTIVE.search(text)) or any(rule[1].search(text) for rule in VAGUE_RULES),
        bool(HEDGE_CUE_RE.search(text) or HEDGE.search(text)),
        bool(NEGATION_CUE_RE.search(text)),
        bool(conflict(text)),
        bool(re.search(r"\d|[$₹€£]", text)),
    )


def extract_request_constraint_vector(request_text: str) -> Tuple[np.ndarray, dict]:
    """Extracts normalized budget, urgency, complexity & contradiction signals for Engine D."""
    low = request_text.lower()
    feat_hits = set(m.group(0).lower() for m in _FEATURE_DENSITY_RE.finditer(low))
    feature_density = min(1.0, len(feat_hits) / 8.0)

    has_complex_arch = 1.0 if _COMPLEX_ARCH_RE.search(low) else 0.0
    has_ai_pay_mob = 1.0 if _AI_PAY_MOBILE_RE.search(low) else 0.0
    has_urgency = 1.0 if _URGENCY_RE.search(low) else 0.0
    has_simplicity = 1.0 if _SIMPLICITY_RE.search(low) else 0.0
    contradiction_flag = 1.0 if (has_simplicity > 0.5 and (len(feat_hits) >= 3 or has_complex_arch > 0.5)) else 0.0

    tight_budget = 0.0
    if re.search(r"\b(tight|cheap|nominal|not trying to spend|not spending|low cost|under \$[1-7]\d{2}|under ₹[1-4]\d{4})\b", low):
        tight_budget = 1.0
    for num_s, k_s in re.findall(r"\$\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?\b", low):
        val = float(num_s.replace(",", "")) * (1000.0 if k_s else 1.0)
        if val < 900.0 or (val < 2000.0 and len(feat_hits) >= 4):
            tight_budget = 1.0
    for num_s in re.findall(r"(?:₹|\brs\.?)\s*(\d[\d,]*)", low):
        val = float(num_s.replace(",", ""))
        if val < 35000.0 or (val < 60000.0 and len(feat_hits) >= 4):
            tight_budget = 1.0

    trap_count = len(_SEMANTIC_TRAP_RE.findall(low))
    trap_density = min(1.0, trap_count / 4.0)
    req_vec = _hash_text_vector(request_text, HASH_DIM)
    has_conflict_cue = 1.0 if conflict(request_text) else 0.0

    meta = np.zeros(QUAD_STRUCT_DIM, dtype=np.float32)
    meta[:11] = [
        feature_density,
        has_complex_arch,
        has_ai_pay_mob,
        has_urgency,
        tight_budget,
        contradiction_flag,
        trap_density,
        min(1.0, len(low.split()) / 85.0),
        has_simplicity,
        has_conflict_cue,
        1.0 if "hinglish" in low or "jaldi" in low or "chota" in low else 0.0,
    ]
    info = {
        "feature_hits": len(feat_hits),
        "feature_density": feature_density,
        "has_urgency": bool(has_urgency),
        "tight_budget": bool(tight_budget),
        "contradiction_flag": bool(contradiction_flag),
        "trap_count": trap_count,
    }
    return np.concatenate([req_vec, meta], axis=0), info


def rule_status(request: str, cand: CandidateExtraction) -> str:
    if (
        cand.source_origin == "domain_benchmark"
        or not cand.quote
        or cand.quote.lower() not in request.lower()
    ):
        return "missing"
    return "unclear" if cand.is_hedged or cand.has_vague else "confirmed"


class BriefVerifierNet(nn.Module):
    """Phase 6-8 compatible PyTorch pair classifier classifying (request, candidate) pairs."""

    def __init__(self, input_dim: int = INPUT_DIM, num_classes: int = 3) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Dropout(0.20),
            nn.Linear(128, 64),
            nn.LayerNorm(64),
            nn.GELU(),
            nn.Dropout(0.15),
            nn.Linear(64, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class BriefQuadProjectNet(nn.Module):
    """
    Quadra Multi-Task Project Intelligence Network (Tasks 1, 2, 3):
      - Head A: Feasibility Risk Classifier (4 classes: Feasible / Stretched / Unrealistic / Conflict Trap)
      - Head B: Effort Hours & Contingency Buffer Regressor (hours_low, hours_high, risk_buffer_pct)
      - Head C: Semantic Scope-Trap Risk Probability (binary logit)
    """

    def __init__(self, input_dim: int = QUAD_REQ_DIM) -> None:
        super().__init__()
        self.trunk = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Dropout(0.18),
            nn.Linear(128, 64),
            nn.LayerNorm(64),
            nn.GELU(),
        )
        self.feasibility_head = nn.Linear(64, len(FEASIBILITY_LABELS))
        self.effort_head = nn.Linear(64, 3)
        self.trap_head = nn.Linear(64, 1)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        h = self.trunk(x)
        feas_logits = self.feasibility_head(h)
        raw_eff = self.effort_head(h)
        hours_low = nn.functional.softplus(raw_eff[:, 0]) * 26.0 + 16.0
        hours_span = nn.functional.softplus(raw_eff[:, 1]) * 18.0 + 10.0
        risk_buf = torch.sigmoid(raw_eff[:, 2]) * 30.0 + 10.0
        eff = torch.stack([hours_low, hours_low + hours_span, risk_buf], dim=-1)
        trap_logit = self.trap_head(h).squeeze(-1)
        return feas_logits, eff, trap_logit


@dataclass
class ProjectNeuralPrediction:
    feasibility_label: str
    feasibility_confidence: float
    risk_probs: dict[str, float]
    ml_hours_low: int
    ml_hours_high: int
    ml_risk_buffer_pct: int
    constraint_signals: dict
    trap_probability: float = 0.0


class DLVerifierEngine:
    def __init__(self, folder=None) -> None:
        from .learning import HOME
        pointer = HOME / "active"
        if folder is None and pointer.exists():
            key = pointer.read_text().strip()
            if re.fullmatch(r"[0-9a-f]{32}", key):
                folder = HOME / "models" / key
        self.version = "rules-only"
        self.model = BriefVerifierNet()
        self.quad_model = BriefQuadProjectNet()
        self.validation_accuracy = 0.0
        self.scope_macro_f1 = 0.0
        self.feasibility_accuracy = 0.0
        self.effort_mae_hours = 0.0
        self.loaded = False
        self.quad_loaded = False

        if folder is not None:
            try:
                self._load_if_available(folder / MODEL_PATH.name, folder / METRICS_PATH.name)
            except (OSError, ValueError, TypeError, AttributeError, KeyError, RuntimeError):
                logging.getLogger(__name__).warning("Cannot read selected model. Using baseline.")
                self.loaded = False
        if not self.loaded:
            self._load_if_available(MODEL_PATH, METRICS_PATH)
        self._load_quad_if_available()

    def _load_if_available(self, weights: Path, metrics: Path) -> None:
        if not (weights.exists() and metrics.exists()):
            return
        meta = json.loads(metrics.read_text(encoding="utf-8"))
        if (
            meta.get("feature_version") != FEATURE_VERSION
            or meta.get("weights_sha256") != hashlib.sha256(weights.read_bytes()).hexdigest()
        ):
            return
        state = torch.load(weights, map_location="cpu", weights_only=True)
        self.model.load_state_dict(state)
        self.model.eval()
        self.version = meta["weights_sha256"]
        self.loaded = True
        self.validation_accuracy = float(meta["val_accuracy"])
        self.scope_macro_f1 = float(meta.get("val_macro_f1", 0.0))

    def _load_quad_if_available(self) -> None:
        if QUAD_MODEL_PATH.exists():
            try:
                state = torch.load(QUAD_MODEL_PATH, map_location="cpu", weights_only=True)
                self.quad_model.load_state_dict(state)
                self.quad_model.eval()
                self.quad_loaded = True
            except Exception:
                self.quad_loaded = False
        if QUAD_METRICS_PATH.exists():
            try:
                qm = json.loads(QUAD_METRICS_PATH.read_text(encoding="utf-8"))
                self.feasibility_accuracy = float(qm.get("feasibility_val_accuracy", 0.0))
                self.effort_mae_hours = float(qm.get("effort_val_mae_hours", 0.0))
            except Exception:
                pass

    def probabilities(self, request, quote, candidate):
        if not self.loaded:
            return None
        features = observed_features(request, quote, candidate)
        with torch.no_grad():
            logits = self.model(torch.from_numpy(features).unsqueeze(0))
            return torch.softmax(logits, dim=-1).squeeze(0).numpy()

    def inspect_candidate(self, request, cand):
        final = rule_status(request, cand)
        probs = self.probabilities(request, cand.quote, cand.clarification_needed or cand.title)
        raw = LABELS[int(probs.argmax())] if probs is not None else None
        trap_hit = bool(
            final == "confirmed"
            and not cand.is_negated
            and cand.quote
            and _SEMANTIC_TRAP_RE.search(cand.quote)
        )
        sem_tag = (
            "TBC-MISSING" if final == "missing"
            else "EXPLICIT-EXCLUSION" if cand.is_negated
            else "ML-SCOPE-TRAP" if trap_hit or (raw == "unclear" and final == "confirmed" and float(probs.max()) >= 0.90)
            else "SEMANTIC-HEDGE" if final == "unclear"
            else "QUOTE-VERIFIED"
        )
        return {
            "final": final,
            "raw": raw,
            "raw_score": round(float(probs.max()), 4) if raw else None,
            "final_score": round(float(probs[LABELS.index(final)]), 4) if raw else None,
            "blocked": final == "missing" and raw == "confirmed",
            "semantic_tag": sem_tag,
        }

    def verify_candidate(self, original_request: str, cand: CandidateExtraction) -> Tuple[str, float | None, bool]:
        result = self.inspect_candidate(original_request, cand)
        return result["final"], result["final_score"], result["blocked"]

    def predict_project_intelligence(self, request_text: str) -> ProjectNeuralPrediction:
        x_vec, info = extract_request_constraint_vector(request_text)
        if self.quad_loaded:
            self.quad_model.eval()
            with torch.no_grad():
                f_logits, eff, trap_l = self.quad_model(torch.from_numpy(x_vec).unsqueeze(0))
                probs = torch.softmax(f_logits, dim=-1).squeeze(0).numpy()
                eff_vals = eff.squeeze(0).numpy()
                trap_prob = float(torch.sigmoid(trap_l).item())
            f_idx = int(np.argmax(probs))
            risk_probs = {lbl: round(float(probs[i]), 3) for i, lbl in enumerate(FEASIBILITY_LABELS)}
            return ProjectNeuralPrediction(
                feasibility_label=FEASIBILITY_LABELS[f_idx],
                feasibility_confidence=round(float(probs[f_idx]), 3),
                risk_probs=risk_probs,
                ml_hours_low=max(16, int(round(eff_vals[0]))),
                ml_hours_high=max(24, int(round(eff_vals[1]))),
                ml_risk_buffer_pct=max(12, min(42, int(round(eff_vals[2])))),
                constraint_signals=info,
                trap_probability=round(trap_prob, 3),
            )

        # Graceful deterministic fallback
        trap = info["contradiction_flag"] or (info["tight_budget"] and info["has_urgency"] and info["feature_hits"] >= 3)
        lbl = "Conflict Trap" if trap else "Stretched" if info["feature_hits"] >= 3 else "Feasible"
        base_lo = 26 + info["feature_hits"] * 13
        return ProjectNeuralPrediction(
            feasibility_label=lbl,
            feasibility_confidence=0.80,
            risk_probs={lbl: 0.80},
            ml_hours_low=base_lo,
            ml_hours_high=int(base_lo * 1.45),
            ml_risk_buffer_pct=28 if trap else 18,
            constraint_signals=info,
            trap_probability=0.85 if trap else 0.25,
        )
