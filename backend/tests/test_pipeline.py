from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app, get_pipeline
from backend.schemas import FeedbackPayload

client = TestClient(app)


def test_health_and_quadra_engines():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["dl_verifier_loaded"] is True
    assert data["inkloom_ai_branded"] is True
    assert data["dataset_benchmarks"] >= 10
    assert data["dataset_cases"] >= 100


def test_climate_learning_app_verdict_and_precautionary_lines():
    req = "Make a learning platform for students where they can learn about climate change, with an AI-automated platform and a nice, cool theme."
    res = client.post(
        "/api/analyze",
        json={
            "request_text": req,
            "user_specifications": "Prefer React frontend and interactive quizzes if client approves.",
            "allow_adaption_web": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["originalRequest"] == req
    assert "".join(s["text"] for s in body["annotatedSegments"]) == req

    engine_ids = [t["engineId"] for t in body["engineTraces"]]
    assert engine_ids == ["engine_a_db", "engine_b_adaption", "engine_c_dl_verifier", "engine_d_feasibility"]
    assert body["feasibilitySummary"] is not None
    assert len(body["dependencyInsights"]) >= 1
    assert len(body["agileSprints"]) == 4

    verdict = body["finalVerdict"]
    assert verdict is not None
    assert "Learning platform" in verdict["clientDemandSummary"]
    assert len(verdict["unavailableInfo"]) >= 3
    assert len(verdict["clusteredSuggestions"]) >= 2
    assert len(verdict["roadmap"]) == 4
    prec_topics = " ".join(p["missingTopic"] for p in verdict["precautionaryLines"]).lower()
    assert "student" in prec_topics
    assert "ai" in prec_topics

    domain_findings = [f for f in body["findings"] if "Domain gap check" in f["title"]]
    assert all(f["status"] == "missing" for f in domain_findings)


def test_canonical_zero_assumption_and_pdf_export():
    res = client.post(
        "/api/analyze",
        json={"request_text": "Build a modern website quickly", "allow_adaption_web": False},
    )
    assert res.status_code == 200
    analysis = res.json()

    pdf_res = client.post("/api/report/pdf", json=analysis)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")
    assert len(pdf_res.content) > 2500


def test_hedged_and_negated_clauses():
    req = "Needs a menu, contact form, and maybe online ordering. No blog needed."
    res = client.post("/api/analyze", json={"request_text": req, "allow_adaption_web": False})
    assert res.status_code == 200
    body = res.json()

    confirmed_titles = [f["title"] for f in body["findings"] if f["status"] == "confirmed"]
    unclear_titles = [f["title"] for f in body["findings"] if f["status"] == "unclear"]

    assert "Feature: Menu display" in confirmed_titles
    assert "Feature: Contact form" in confirmed_titles
    assert "Explicit exclusion: Blog / CMS publishing" in confirmed_titles
    assert "Tentative feature: Online ordering" in unclear_titles
    assert "Feature: Online ordering" not in confirmed_titles


def test_reanalyze_with_user_objection():
    base = client.post("/api/analyze", json={"request_text": "Build a modern website quickly", "allow_adaption_web": False}).json()
    quickly_finding = next(f for f in base["findings"] if f.get("quote") == "quickly")

    re_res = client.post(
        "/api/reanalyze",
        json={
            "original_request": base["originalRequest"],
            "user_specifications": "3 pages max",
            "objection_note": "Client confirmed Nov 20 launch",
            "clarifications": [{"finding_id": quickly_finding["id"], "answer": "Launch Nov 20, 2026"}],
            "dismissed_ids": [],
        },
    )
    assert re_res.status_code == 200
    updated = re_res.json()
    fields = {f["key"]: f for f in updated["briefFields"]}
    assert "Nov 20, 2026" in fields["timeline"]["value"]
    assert updated["clarityScore"] > base["clarityScore"]


def test_feedback_collection_only(tmp_path, monkeypatch):
    import backend.feedback_store as fb_mod

    temp_log = tmp_path / "feedback_test.jsonl"
    temp_csv = tmp_path / "feedback_test.csv"
    monkeypatch.setattr(fb_mod, "FEEDBACK_LOG_PATH", temp_log)
    monkeypatch.setattr(fb_mod, "FEEDBACK_CSV_PATH", temp_csv)

    res = client.post(
        "/api/feedback",
        json={
            "request_category": "EdTech / Learning Platform",
            "clarity_score": 45,
            "approved": True,
            "rating": 5,
            "feedback_words": "Clear brief and helpful warnings",
            "diagnostic_note": "Helpful precautionary lines",
            "request_snippet": "Build a student learning platform",
            "manual_edits_count": 0,
            "confirmed_count": 3,
            "unclear_count": 2,
            "missing_count": 5,
        },
    )
    assert res.status_code == 200
    stats = res.json()
    assert stats["csvRowCount"] == 1
    assert temp_csv.exists()
    csv_txt = temp_csv.read_text(encoding="utf-8-sig")
    assert "Clear brief and helpful warnings" in csv_txt
    assert stats["totalReviews"] == 1
    assert stats["acceptanceRate"] == 100.0
    assert stats["avgRating"] == 5.0

    p = get_pipeline()
    stats2 = p.feedback_store.log_feedback(FeedbackPayload(approved=False, rating=3, diagnostic_note="Missing grade detail"))
    assert stats2.totalReviews == 2
    assert stats2.acceptanceRate == 50.0


def test_recommender_engine_and_pdf_with_estimate():
    req = "Make a learning platform for students where they can learn about climate change with AI tutor"
    res = client.post(
        "/api/recommend",
        json={
            "request_text": req,
            "user_specifications": "React + FastAPI",
            "project_type": "website",
            "matched_category": "EdTech / Learning Platform",
            "clarity_score": 28,
            "confirmed_count": 3,
            "unclear_count": 2,
            "missing_count": 8,
            "confirmed_features": ["Learning topic: climate change"],
            "allow_live_web": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert len(body["paths"]) == 3
    assert any(p["isRecommended"] for p in body["paths"])
    assert body["estimatorSeed"]["hasAi"] is True
    assert body["estimatorSeed"]["riskBufferPercent"] >= 15

    # Export PDF including Cost Estimate payload
    base = client.post("/api/analyze", json={"request_text": req, "allow_adaption_web": False}).json()
    base["costEstimate"] = {
        "pathName": body["paths"][1]["name"],
        "stack": body["paths"][1]["recommendedStack"],
        "currency": "INR",
        "quoteRange": "₹85,000 - ₹1,15,000",
        "recommendedQuote": "₹98,000",
        "effortHours": "65-85 hrs",
        "estimatedWeeks": "3-4 weeks",
        "guidance": body["primaryGuidance"],
        "milestones": ["Milestone 1 (30%): ₹29,400", "Milestone 2 (40%): ₹39,200", "Milestone 3 (30%): ₹29,400"],
    }
    pdf_res = client.post("/api/report/pdf", json=base)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")


def test_engine_d_conflict_trap_and_dependency_graph():
    req = (
        "Build a simple basic e-commerce website with AI chatbot, OTP login, "
        "Razorpay checkout, live delivery tracking and admin dashboard by next Friday under ₹15,000."
    )
    res = client.post("/api/analyze", json={"request_text": req, "allow_adaption_web": False})
    assert res.status_code == 200
    body = res.json()

    feas = body["feasibilitySummary"]
    assert feas is not None
    assert feas["riskTier"] in ("Conflict Trap", "Unrealistic")
    assert feas["score"] < 55
    assert feas["timelinePressureIndex"] >= 1.5
    assert feas["mlEffortHoursLow"] >= 30
    assert len(feas["conflicts"]) >= 2

    deps = body["dependencyInsights"]
    assert len(deps) >= 2
    assert sum(d["hiddenHours"] for d in deps) >= 14

    rec_res = client.post(
        "/api/recommend",
        json={
            "request_text": req,
            "clarity_score": body["clarityScore"],
            "confirmed_count": body["counts"]["confirmed"],
            "unclear_count": body["counts"]["unclear"],
            "missing_count": body["counts"]["missing"],
            "feasibility_score": feas["score"],
            "ml_effort_low": feas["mlEffortHoursLow"],
            "ml_effort_high": feas["mlEffortHoursHigh"],
            "ml_risk_buffer": feas["mlRiskBufferPct"],
            "dependency_hours": feas["hiddenDependencyHours"],
            "allow_live_web": False,
        },
    )
    assert rec_res.status_code == 200
    rec = rec_res.json()
    assert rec["recommendedPathId"] == "lean_mvp"
    assert rec["estimatorSeed"]["mlPredictedHoursLow"] == feas["mlEffortHoursLow"]
    assert rec["estimatorSeed"]["dependencyHours"] == feas["hiddenDependencyHours"]
