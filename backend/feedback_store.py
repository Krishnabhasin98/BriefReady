from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .schemas import FeedbackPayload, FeedbackStats

ROOT_DIR = Path(__file__).resolve().parent.parent
FEEDBACK_LOG_PATH = ROOT_DIR / "datasets" / "feedback_log.jsonl"


class FeedbackStore:
    """Clean feedback data collection store (no ML training loop)."""

    def log_feedback(self, fb: FeedbackPayload) -> FeedbackStats:
        FEEDBACK_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_category": fb.request_category,
            "clarity_score": fb.clarity_score,
            "approved": fb.approved,
            "rating": fb.rating,
            "diagnostic_note": fb.diagnostic_note,
            "manual_edits_count": fb.manual_edits_count,
            "confirmed_count": fb.confirmed_count,
            "unclear_count": fb.unclear_count,
            "missing_count": fb.missing_count,
        }
        with FEEDBACK_LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return self.get_stats()

    def get_stats(self) -> FeedbackStats:
        if not FEEDBACK_LOG_PATH.exists():
            return FeedbackStats(totalReviews=0, approvedCount=0, acceptanceRate=0.0, avgRating=0.0)
        rows = []
        for line in FEEDBACK_LOG_PATH.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
        total = len(rows)
        if total == 0:
            return FeedbackStats(totalReviews=0, approvedCount=0, acceptanceRate=0.0, avgRating=0.0)
        approved = sum(1 for r in rows if r.get("approved"))
        avg_r = sum(float(r.get("rating", 3)) for r in rows) / total
        return FeedbackStats(
            totalReviews=total,
            approvedCount=approved,
            acceptanceRate=round((approved / total) * 100.0, 1),
            avgRating=round(avg_r, 2),
        )
