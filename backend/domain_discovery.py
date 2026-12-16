from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .schemas import DomainContextSummary, EngineTrace

ROOT_DIR = Path(__file__).resolve().parent.parent
BENCHMARKS_PATH = ROOT_DIR / "datasets" / "briefready_domain_benchmarks.json"
REQUESTS_DATASET_PATH = ROOT_DIR / "datasets" / "briefready_client_requests_dataset.jsonl"
EXPANDED_DATASET_PATH = ROOT_DIR / "datasets" / "briefready_expanded_corpus.jsonl"
WEB_BENCHMARKS_PATH = ROOT_DIR / "datasets" / "briefready_domain_benchmarks_web.json"
WEB_CACHE_PATH = ROOT_DIR / "datasets" / "web_discovery_cache.json"

DATASET_HIT_THRESHOLD = 0.16


class DomainDiscoveryEngine:
    """
    Engine A (Database Engine) + Engine B (Adaption AI Web Engine).
    1. Engine A queries our local dataset (domain benchmarks, client cases, and curated web benchmarks).
    2. When Engine A registers a MISS/low match or a reference URL is given, Engine B executes
       live adaptive web discovery (cached locally for zero redundant requests).
    """

    def __init__(self) -> None:
        self.benchmarks: list[dict] = []
        if BENCHMARKS_PATH.exists():
            self.benchmarks = json.loads(BENCHMARKS_PATH.read_text(encoding="utf-8"))

        self.web_refs: list[dict] = []
        if WEB_BENCHMARKS_PATH.exists():
            self.web_refs = json.loads(WEB_BENCHMARKS_PATH.read_text(encoding="utf-8"))

        self.dataset_cases: list[dict] = []
        for ds_path in (REQUESTS_DATASET_PATH, EXPANDED_DATASET_PATH):
            if ds_path.exists():
                self.dataset_cases.extend(
                    json.loads(line)
                    for line in ds_path.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                )

        self._corpus_docs = [
            f"{b['category']} {' '.join(b.get('keywords', []))} {' '.join(b.get('typical_pages', []))} {' '.join(b.get('common_features', []))}"
            for b in self.benchmarks
        ]
        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        self._matrix = self._vectorizer.fit_transform(self._corpus_docs) if self._corpus_docs else None

    def _load_cache(self) -> dict:
        if WEB_CACHE_PATH.exists():
            try:
                return json.loads(WEB_CACHE_PATH.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_cache(self, cache: dict) -> None:
        WEB_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        WEB_CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")

    def _get_web_api_key(self) -> str:
        return (
            os.environ.get("ADAPTION_WEB_API_KEY", "").strip()
            or os.environ.get("TINYFISH_API_KEY", "").strip()
        )

    def _web_search_query(self, query_text: str) -> tuple[list[str], list[str], bool]:
        clean_q = re.sub(r"\s+", " ", query_text.strip())[:140]
        cache = self._load_cache()
        cache_key = f"search::{clean_q.lower()}"
        if cache_key in cache:
            ent = cache[cache_key]
            return ent.get("urls", []), ent.get("snippets", []), False

        api_key = self._get_web_api_key()
        if not api_key or not clean_q:
            return [], [], False

        url = f"https://api.search.tinyfish.ai?query={urllib.parse.quote_plus(clean_q)}"
        req = urllib.request.Request(
            url,
            headers={"X-API-Key": api_key, "User-Agent": "BriefReady/2.0"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = json.loads(resp.read().decode("utf-8"))

        items = raw if isinstance(raw, list) else raw.get("results") or raw.get("data") or []
        urls: list[str] = []
        snippets: list[str] = []
        for it in items[:4]:
            if not isinstance(it, dict):
                continue
            u = it.get("url") or it.get("link") or ""
            title = it.get("title") or ""
            snip = it.get("snippet") or it.get("description") or ""
            if u and u not in urls:
                urls.append(u)
            text = f"{title}: {snip}".strip(": ").strip()
            if text:
                snippets.append(text[:160])

        cache[cache_key] = {"urls": urls, "snippets": snippets}
        self._save_cache(cache)
        return urls, snippets, True

    def _web_fetch_url(self, url: str) -> tuple[list[str], list[str], bool]:
        clean_url = url.strip()
        if not clean_url.startswith(("http://", "https://")):
            clean_url = f"https://{clean_url}"

        cache = self._load_cache()
        if clean_url in cache:
            ent = cache[clean_url]
            return ent.get("pages", []), ent.get("headings", []), False

        api_key = self._get_web_api_key()
        if not api_key:
            return [], [], False

        payload = json.dumps({"urls": [clean_url], "format": "markdown", "links": True}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.fetch.tinyfish.ai",
            data=payload,
            headers={
                "X-API-Key": api_key,
                "Content-Type": "application/json",
                "User-Agent": "BriefReady/2.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = json.loads(resp.read().decode("utf-8"))

        items = raw if isinstance(raw, list) else raw.get("results") or raw.get("data") or [raw]
        item = items[0] if items and isinstance(items[0], dict) else {}
        md = item.get("markdown") or item.get("content") or ""
        headings = [h.strip("# ").strip() for h in md.splitlines() if h.startswith("#") and 3 <= len(h.strip("# ").strip()) <= 65][:6]
        pages = []
        for m in re.findall(r"\[([A-Za-z0-9 &/-]{2,26})\]\([^)]+\)", md):
            lbl = m.strip()
            if lbl not in pages:
                pages.append(lbl)
            if len(pages) >= 6:
                break

        cache[clean_url] = {"pages": pages, "headings": headings}
        self._save_cache(cache)
        return pages, headings, True

    def run_discovery(
        self,
        combined_text: str,
        reference_url: Optional[str] = None,
        allow_adaption_web: bool = True,
    ) -> tuple[DomainContextSummary, EngineTrace, EngineTrace]:
        # ---------------- ENGINE A: DATABASE LOOKUP ----------------
        t0 = time.perf_counter()
        best_score = 0.0
        best: dict = {}
        if self.benchmarks and self._matrix is not None:
            q_vec = self._vectorizer.transform([combined_text])
            sims = cosine_similarity(q_vec, self._matrix)[0]
            best_idx = int(sims.argmax())
            best_score = float(sims[best_idx])
            best = self.benchmarks[best_idx]

        dataset_hit = best_score >= DATASET_HIT_THRESHOLD and bool(best)
        matched_cat = best.get("category", "General Web / Software Project") if best_score > 0.03 else "Unclassified / Niche Domain"

        matching_web = next(
            (r for r in self.web_refs if matched_cat.split("/")[0].strip().lower() in r["category"].lower()),
            None,
        )
        ref_urls: list[str] = []
        if reference_url and reference_url.strip():
            ref_urls.append(reference_url.strip())
        elif matching_web:
            ref_urls.append(matching_web["reference_url"])

        pages = [f"{p} (Dataset suggestion — To be confirmed)" for p in best.get("typical_pages", [])[:5]] if best else []
        t_a = round((time.perf_counter() - t0) * 1000.0, 2)

        trace_a = EngineTrace(
            engineId="engine_a_db",
            name="Engine A · Database",
            role="Searches internal domain benchmarks & verified brief dataset",
            status="hit" if dataset_hit else "miss",
            latencyMs=t_a,
            summary=(
                f"Matched '{matched_cat}' (score {best_score:.2f}) across {len(self.benchmarks)} categories & {len(self.dataset_cases)} verified cases."
                if dataset_hit
                else f"Dataset MISS ({best_score:.2f} < {DATASET_HIT_THRESHOLD}) — escalating to Engine B (Adaption AI Web Discovery)."
            ),
            highlights=[
                f"Category: {matched_cat}",
                *(f"Typical Page: {p}" for p in best.get("typical_pages", [])[:3]),
            ],
        )

        # ---------------- ENGINE B: ADAPTION AI WEB ENGINE ----------------
        t1 = time.perf_counter()
        adaption_triggered = False
        adaption_notes: list[str] = []
        web_status: str = "cached"

        should_call_web = allow_adaption_web and (not dataset_hit or bool(reference_url and reference_url.strip()))

        if should_call_web:
            if reference_url and reference_url.strip():
                try:
                    live_pages, live_heads, did_fetch = self._web_fetch_url(reference_url.strip())
                    adaption_triggered = did_fetch
                    web_status = "triggered" if did_fetch else "cached"
                    if live_pages:
                        pages = [f"{p} (Adaption AI Web — To be confirmed)" for p in live_pages[:5]]
                    if live_heads:
                        adaption_notes.extend([f"Observed section from {reference_url}: {h}" for h in live_heads[:3]])
                except Exception:
                    web_status = "skipped"
            if not dataset_hit:
                try:
                    search_q = f"{' '.join(combined_text.split()[:10])} website features architecture best practices"
                    s_urls, s_snips, did_search = self._web_search_query(search_q)
                    adaption_triggered = adaption_triggered or did_search
                    web_status = "triggered" if did_search else "cached"
                    for u in s_urls:
                        if u not in ref_urls:
                            ref_urls.append(u)
                    adaption_notes.extend(s_snips[:3])
                except Exception:
                    web_status = "skipped"
        elif matching_web:
            web_status = "cached"
            adaption_notes = [
                f"Adaption AI indexed headings from {matching_web['reference_url']}: {', '.join(matching_web.get('observed_headings', [])[:3])}"
            ]
        else:
            web_status = "cached"

        t_b = round((time.perf_counter() - t1) * 1000.0, 2)
        trace_b = EngineTrace(
            engineId="engine_b_adaption",
            name="Engine B · Adaption AI Web",
            role="Extracts adaptive market & structural site benchmarks",
            status=web_status,  # type: ignore[arg-type]
            latencyMs=t_b,
            summary=(
                f"Adaption AI extracted {len(adaption_notes)} live/cached insights & {len(ref_urls)} reference benchmarks."
                if adaption_notes
                else f"Retrieved {len(ref_urls)} cached Adaption AI reference benchmarks."
            ),
            highlights=adaption_notes[:3] or [f"Ref: {u}" for u in ref_urls[:2]],
        )

        ctx = DomainContextSummary(
            matchedCategory=matched_cat,
            datasetHit=dataset_hit,
            similarityScore=round(best_score, 3),
            uiThemes=best.get("ui_themes", [])[:3] if best else ["Clean accessible interface", "Mobile-first responsive layout"],
            recommendedStacks=best.get("languages_and_stacks", [])[:3] if best else ["React + TypeScript", "Python + FastAPI"],
            suggestedPagesTbc=pages,
            suggestedQuestions=best.get("standard_missing_questions", [])[:3] if best else [
                "Who are the exact primary users and what must they do on day one?",
                "What target launch date, budget range, and content owner apply?",
            ],
            referenceUrls=ref_urls[:4],
            adaptionWebTriggered=adaption_triggered,
            adaptionWebNotes=adaption_notes[:4],
        )

        return ctx, trace_a, trace_b
