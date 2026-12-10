from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Tuple

import numpy as np
import torch
import torch.nn as nn

from .extractor import CandidateExtraction

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT_DIR / "backend" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "dl_verifier.pt"
METRICS_PATH = ARTIFACTS_DIR / "dl_metrics.json"

LABELS = ["confirmed", "unclear", "missing"]
HASH_DIM = 96
STRUCT_DIM = 8
INPUT_DIM = HASH_DIM * 4 + STRUCT_DIM


def _hash_text_vector(text: str, dim: int = HASH_DIM) -> np.ndarray:
    vec = np.zeros(dim, dtype=np.float32)
    clean = re.sub(r"[^a-z0-9\s$]", " ", text.lower())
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


class BriefVerifierNet(nn.Module):
    """Lightweight PyTorch neural verifier classifying (request, candidate) pairs."""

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


class DLVerifierEngine:
    def __init__(self) -> None:
        self.model = BriefVerifierNet()
        self.validation_accuracy = 0.0
        self.loaded = False
        self._load_if_available()

    def _load_if_available(self) -> None:
        if MODEL_PATH.exists():
            state = torch.load(MODEL_PATH, map_location="cpu", weights_only=True)
            self.model.load_state_dict(state)
            self.model.eval()
            self.loaded = True
        if METRICS_PATH.exists():
            try:
                m = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
                self.validation_accuracy = float(m.get("val_accuracy", 0.0))
            except Exception:
                pass

    def verify_candidate(
        self,
        original_request: str,
        cand: CandidateExtraction,
    ) -> Tuple[str, float, bool]:
        """
        Runs PyTorch neural inference AND enforces the Zero-Assumption Truth Gate.
        Returns (final_status, confidence, was_blocked_hallucination).
        """
        cand_text = f"{cand.title} {cand.quote or ''}".strip()
        feats = encode_pair_features(
            request_text=original_request,
            candidate_text=cand_text,
            quote=cand.quote,
            has_vague=cand.has_vague,
            has_hedge=cand.is_hedged,
            is_negated=cand.is_negated,
            is_domain_benchmark=(cand.source_origin == "domain_benchmark"),
            has_concrete_value=cand.has_concrete_value,
        )

        if self.loaded:
            self.model.eval()
            with torch.no_grad():
                logits = self.model(torch.from_numpy(feats).unsqueeze(0))
                probs = torch.softmax(logits, dim=-1).squeeze(0).numpy()
            pred_idx = int(np.argmax(probs))
            pred_label = LABELS[pred_idx]
            confidence = float(probs[pred_idx])
        else:
            pred_label = cand.proposed_status
            confidence = 0.78

        # HARD ZERO-ASSUMPTION TRUTH GATE:
        # 1. Domain benchmarks or claims without an exact verbatim quote in original_request
        #    can NEVER become "confirmed".
        quote_in_text = bool(cand.quote and cand.quote.lower() in original_request.lower())
        blocked_hallucination = False

        if cand.source_origin == "domain_benchmark" or not quote_in_text:
            if pred_label == "confirmed":
                blocked_hallucination = True
            return "missing", round(max(confidence, 0.85), 3), blocked_hallucination

        # 2. Hedged or vague expressions must stay "unclear"
        if cand.is_hedged or cand.has_vague:
            return "unclear", round(confidence, 3), False

        # 3. Quote-backed explicit requirements / exclusions -> "confirmed"
        return "confirmed", round(max(confidence, 0.80 if pred_label == "confirmed" else confidence), 3), False
