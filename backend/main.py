from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI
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
        "dl_verifier_loaded": p.dl_verifier.loaded,
        "dl_validation_accuracy": round(p.dl_verifier.validation_accuracy * 100.0, 1),
        "adaption_web_configured": bool(os.getenv("ADAPTION_WEB_API_KEY") or os.getenv("TINYFISH_API_KEY")),
        "dataset_benchmarks": len(p.domain_engine.benchmarks),
    }


@app.post("/api/analyze", response_model=BriefAnalysisResponse)
def analyze_request(payload: AnalyzeRequestPayload) -> BriefAnalysisResponse:
    p = get_pipeline()
    return p.analyze(
        request_text=payload.request_text,
        user_specifications=payload.user_specifications,
        reference_url=payload.reference_url,
        allow_adaption_web=payload.allow_adaption_web,
    )


@app.post("/api/reanalyze", response_model=BriefAnalysisResponse)
def reanalyze_request(payload: ReanalyzeRequestPayload) -> BriefAnalysisResponse:
    p = get_pipeline()
    return p.analyze(
        request_text=payload.original_request,
        user_specifications=payload.user_specifications,
        reference_url=payload.reference_url,
        allow_adaption_web=False,
        objection_note=payload.objection_note,
        clarifications=payload.clarifications,
        dismissed_ids=payload.dismissed_ids,
    )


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


@app.get("/api/feedback/stats", response_model=FeedbackStats)
def get_feedback_stats() -> FeedbackStats:
    p = get_pipeline()
    return p.feedback_store.get_stats()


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
