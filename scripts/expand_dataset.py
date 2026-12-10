"""
BriefReady Dataset Expansion Script (Adaption AI Web Discovery + Groq)
Uses:
  1. Adaptive Web Discovery endpoint (ADAPTION_WEB_API_KEY)
  2. Groq API (GROQ_API_KEY) - optional synthetic zero-assumption row expansion

Reads keys automatically from local .env (gitignored) or environment variables.
Never hardcode API keys in this file.
"""

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"
OUT_BENCHMARKS = ROOT_DIR / "datasets" / "briefready_domain_benchmarks_web.json"
OUT_REQUESTS = ROOT_DIR / "datasets" / "briefready_groq_generated_dataset.jsonl"


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def fetch_web_references(targets: list[dict]) -> list[dict]:
    api_key = (
        os.environ.get("ADAPTION_WEB_API_KEY", "").strip()
        or os.environ.get("TINYFISH_API_KEY", "").strip()
    )
    if not api_key:
        raise RuntimeError("Web discovery API key is not set.")

    urls = [t["url"] for t in targets[:10]]
    payload = json.dumps({"urls": urls, "format": "markdown", "links": True}).encode("utf-8")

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

    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    results_list = raw if isinstance(raw, list) else raw.get("results") or raw.get("data") or [raw]
    benchmarks = []
    for idx, target in enumerate(targets[:10]):
        item = results_list[idx] if idx < len(results_list) else {}
        md = item.get("markdown") or item.get("content") or item.get("text") or "" if isinstance(item, dict) else ""
        links = item.get("links") or [] if isinstance(item, dict) else []

        headings = [
            h.strip("# ").strip()
            for h in md.splitlines()
            if h.startswith("#") and 3 <= len(h.strip("# ").strip()) <= 70
        ][:8]

        nav_pages = []
        for lk in links:
            href = lk.get("url") or lk.get("href") or "" if isinstance(lk, dict) else str(lk)
            text = lk.get("text") or "" if isinstance(lk, dict) else ""
            label = text.strip() or href.rstrip("/").split("/")[-1]
            if label and 2 <= len(label) <= 28 and not label.startswith("http") and label not in nav_pages:
                nav_pages.append(label)
            if len(nav_pages) >= 8:
                break

        if not nav_pages and md:
            for m in re.findall(r"\[([A-Za-z0-9 &/-]{2,26})\]\([^)]+\)", md):
                clean = m.strip()
                if clean and clean not in nav_pages:
                    nav_pages.append(clean)
                if len(nav_pages) >= 8:
                    break

        benchmarks.append({
            "category": target["category"],
            "reference_url": target["url"],
            "fetched_via": "Adaption AI Web Discovery",
            "markdown_chars": len(md),
            "observed_headings": headings,
            "observed_page_links": nav_pages,
            "tbc_note": "Reference signals only — NEVER mark as Confirmed unless explicitly requested by client.",
        })

    return benchmarks


def generate_zero_assumption_rows_with_groq(count: int = 10) -> list[dict]:
    from groq import Groq

    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    prompt = f"""
Generate {count} realistic, diverse client project requests sent by email or chat to freelancers/small teams,
paired with strict BriefReady zero-assumption extraction JSON objects.
Every confirmed and unclear item MUST include an exact verbatim quote substring from original_request.
Unresolved fields MUST say "To be confirmed". Output JSON: {{"records": [...]}}
"""
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "You output strict JSON following zero-assumption project scoping rules."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        response_format={"type": "json_object"},
    )
    parsed = json.loads(completion.choices[0].message.content)
    records = parsed.get("records", [])

    verified = []
    for r in records:
        orig_lower = r.get("original_request", "").lower()
        r["confirmed"] = [c for c in r.get("confirmed", []) if c.get("quote", "").lower() in orig_lower]
        r["unclear"] = [u for u in r.get("unclear", []) if u.get("quote", "").lower() in orig_lower]
        verified.append(r)
    return verified


if __name__ == "__main__":
    load_dotenv(ENV_PATH)

    if os.getenv("ADAPTION_WEB_API_KEY") or os.getenv("TINYFISH_API_KEY"):
        targets = [
            {"category": "B2B SaaS Marketing Website", "url": "https://linear.app"},
            {"category": "EdTech / Climate Learning", "url": "https://climate.nasa.gov"},
            {"category": "E-Commerce / Storefront", "url": "https://www.allbirds.com"},
            {"category": "Developer / Agency Portfolio", "url": "https://astro.build"},
        ]
        try:
            benchmarks = fetch_web_references(targets)
            OUT_BENCHMARKS.parent.mkdir(parents=True, exist_ok=True)
            OUT_BENCHMARKS.write_text(json.dumps(benchmarks, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Saved {len(benchmarks)} reference benchmarks -> {OUT_BENCHMARKS}")
        except urllib.error.HTTPError as e:
            print(f"Web discovery HTTP {e.code}: {e.read().decode('utf-8', errors='replace')[:200]}")
        except Exception as e:
            print(f"Web discovery error: {e}")

    if os.getenv("GROQ_API_KEY"):
        rows = generate_zero_assumption_rows_with_groq(count=10)
        OUT_REQUESTS.parent.mkdir(parents=True, exist_ok=True)
        with OUT_REQUESTS.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"Saved {len(rows)} quote-verified Groq records -> {OUT_REQUESTS}")
