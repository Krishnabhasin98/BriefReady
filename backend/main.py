from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from .learning import Correction, analysis_id, submit
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from .pdf_report import generate_branded_pdf
from .pipeline import BriefReadyPipeline
from .recommender import ProjectRecommenderEngine
from .schemas import (
    AnalyzeRequestPayload,
    BriefAnalysisResponse,
    FeedbackPayload,
    FeedbackStats,
    ReanalyzeRequestPayload,
    RecommendationPlanResponse,
    RecommendRequestPayload,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

OPERATOR = len(os.environ.get("BRIEFREADY_OPERATOR_KEY", "")) >= 32

app = FastAPI(
    title="BriefReady Three-Engine AI API",
    version="2.0.0",
    description="Three-Engine Zero-Assumption Project Brief Reviewer (Database Engine + Adaption AI Web Engine + PyTorch DL Verifier) by wecoders.in.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_pipeline: Optional[BriefReadyPipeline] = None
_recommender: Optional[ProjectRecommenderEngine] = None


def get_pipeline() -> BriefReadyPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = BriefReadyPipeline()
    return _pipeline


def get_recommender() -> ProjectRecommenderEngine:
    global _recommender
    if _recommender is None:
        _recommender = ProjectRecommenderEngine()
    return _recommender


@app.get("/api/health")
def health() -> dict:
    p = get_pipeline()
    return {
        "status": "ok",
        "model_version": p.dl_verifier.version,
        "quadra_engine_ready": p.dl_verifier.loaded and p.dl_verifier.quad_loaded,
        "dl_verifier_loaded": p.dl_verifier.loaded,
        "dl_validation_accuracy": round(p.dl_verifier.validation_accuracy * 100.0, 1),
        "scope_macro_f1": round(p.dl_verifier.scope_macro_f1 * 100.0, 1),
        "feasibility_accuracy": round(p.dl_verifier.feasibility_accuracy * 100.0, 1),
        "effort_mae_hours": round(p.dl_verifier.effort_mae_hours, 2),
        "adaption_web_configured": bool(os.getenv("ADAPTION_WEB_API_KEY") or os.getenv("TINYFISH_API_KEY")),
        "inkloom_ai_branded": True,
        "dataset_benchmarks": len(p.domain_engine.benchmarks),
        "dataset_cases": len(p.domain_engine.dataset_cases),
    }


@app.post("/api/analyze", response_model=BriefAnalysisResponse)
def analyze_request(payload: AnalyzeRequestPayload) -> BriefAnalysisResponse:
    p = get_pipeline()
    result = p.analyze(
        request_text=payload.request_text,
        user_specifications=payload.user_specifications,
        reference_url=payload.reference_url,
        allow_adaption_web=payload.allow_adaption_web,
    )
    if p.dl_verifier.loaded:
        result.analysisId = analysis_id(result.originalRequest, p.dl_verifier.version)
    if OPERATOR:
        record("analysis", result.clarityScore)
    return result


@app.post("/api/reanalyze", response_model=BriefAnalysisResponse)
def reanalyze_request(payload: ReanalyzeRequestPayload) -> BriefAnalysisResponse:
    p = get_pipeline()
    result = p.analyze(
        request_text=payload.original_request,
        user_specifications=payload.user_specifications,
        reference_url=payload.reference_url,
        allow_adaption_web=False,
        objection_note=payload.objection_note,
        clarifications=payload.clarifications,
        dismissed_ids=payload.dismissed_ids,
    )
    if p.dl_verifier.loaded:
        result.analysisId = analysis_id(result.originalRequest, p.dl_verifier.version)
    if OPERATOR:
        record("recheck", result.clarityScore)
    return result


@app.post("/api/report/pdf")
def export_pdf_report(analysis: BriefAnalysisResponse) -> Response:
    pdf_bytes = generate_branded_pdf(analysis)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="BriefReady_Final_Verdict_Report.pdf"'},
    )


@app.post("/api/feedback", response_model=FeedbackStats)
def submit_feedback(payload: FeedbackPayload) -> FeedbackStats:
    p = get_pipeline()
    return p.feedback_store.log_feedback(payload)


@app.post("/api/feedback/corrections")
def add_correction(payload: Correction):
    try:
        return submit(get_pipeline(), payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/feedback/stats", response_model=FeedbackStats)
def get_feedback_stats() -> FeedbackStats:
    p = get_pipeline()
    return p.feedback_store.get_stats()


@app.get("/api/feedback/mining")
def get_feedback_mining_metrics() -> dict:
    import json
    from .feedback_miner import MINING_METRICS_OUT, run_feedback_mining_and_analysis

    metrics = (
        json.loads(MINING_METRICS_OUT.read_text(encoding="utf-8"))
        if MINING_METRICS_OUT.exists()
        else run_feedback_mining_and_analysis()
    )
    stats = get_pipeline().feedback_store.get_stats()
    metrics["live_user_csv_feedback_rows"] = stats.csvRowCount
    metrics["live_user_avg_rating"] = stats.avgRating
    metrics["live_efficiency_gain_pct"] = stats.efficiencyGainPct
    return metrics


@app.post("/api/feedback/retrain")
def retrain_from_feedback() -> dict:
    import json
    from .feedback_miner import MINING_METRICS_OUT, run_feedback_mining_and_analysis
    from .train_models import train_quad_project_net

    quad = train_quad_project_net()
    p = get_pipeline()
    p.dl_verifier._load_quad_if_available()
    metrics = (
        json.loads(MINING_METRICS_OUT.read_text(encoding="utf-8"))
        if MINING_METRICS_OUT.exists()
        else run_feedback_mining_and_analysis()
    )
    stats = p.feedback_store.get_stats()
    metrics["live_user_csv_feedback_rows"] = stats.csvRowCount
    metrics["live_user_avg_rating"] = stats.avgRating
    metrics["live_efficiency_gain_pct"] = stats.efficiencyGainPct
    MINING_METRICS_OUT.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return {"status": "retrained", "mining": metrics, "quad_model": quad}


@app.get("/api/feedback/csv")
def download_feedback_csv() -> Response:
    from .feedback_store import CSV_COLUMNS, FEEDBACK_CSV_PATH
    if FEEDBACK_CSV_PATH.exists():
        data = FEEDBACK_CSV_PATH.read_text(encoding="utf-8-sig")
    else:
        data = ",".join(CSV_COLUMNS) + "\n"
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="BriefReady_User_Feedback.csv"'},
    )


@app.get("/api/benchmarks")
def list_benchmarks() -> dict:
    p = get_pipeline()
    return {
        "categories": [b["category"] for b in p.domain_engine.benchmarks],
        "web_references": p.domain_engine.web_refs,
    }


@app.post("/api/recommend", response_model=RecommendationPlanResponse)
def recommend_project_plan(payload: RecommendRequestPayload) -> RecommendationPlanResponse:
    return get_recommender().recommend(payload)


# Public synthetic views need no server. Local review tools are opt-in.
if OPERATOR:
    from .activity import record
    from .operator_api import router as operator_router
    app.include_router(operator_router)
