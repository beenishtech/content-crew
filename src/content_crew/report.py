"""Pure helpers that turn raw agent outputs into the final report.

Nothing here imports CrewAI, so it is fast to unit test.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

FACT_CHECK_DELIMITER = "---FACT-CHECK NOTES---"

SEO_DEFAULTS = {
    "seo_title": "",
    "meta_description": "",
    "keywords": [],
    "suggested_headings": [],
}


def slugify(text: str, max_length: int = 60) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_length].strip("-") or "report"


def split_editor_output(text: str) -> tuple[str, str]:
    """Split the editor's answer into (article, fact_check_notes)."""
    if FACT_CHECK_DELIMITER in text:
        article, notes = text.split(FACT_CHECK_DELIMITER, 1)
        return article.strip(), notes.strip()
    return text.strip(), "No fact-check notes were returned by the editor."


def parse_seo(text: str) -> dict:
    """Parse the SEO agent's JSON, tolerating code fences and extra prose."""
    result = dict(SEO_DEFAULTS)
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    candidates = [cleaned]
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if match:
        candidates.append(match.group(0))

    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            for key in SEO_DEFAULTS:
                if key in data:
                    result[key] = data[key]
            return result
    return result


def _bullets(items) -> str:
    if not items:
        return "_None provided._"
    if isinstance(items, str):
        return items
    return "\n".join(f"- {item}" for item in items)


def build_report(
    topic: str,
    research: str,
    outline: str,
    article: str,
    fact_check_notes: str,
    seo: dict,
    generated_at: datetime | None = None,
) -> str:
    stamp = (generated_at or datetime.now()).strftime("%Y-%m-%d %H:%M")
    return f"""# Content Report: {topic}

_Generated on {stamp}_

## 1. SEO Package

- **SEO title:** {seo.get("seo_title") or "_n/a_"}
- **Meta description:** {seo.get("meta_description") or "_n/a_"}

**Keywords**

{_bullets(seo.get("keywords"))}

**Suggested headings**

{_bullets(seo.get("suggested_headings"))}

## 2. Final Article

{article}

## 3. Editor and Fact-Check Notes

{fact_check_notes}

## 4. Content Strategy (Audience and Outline)

{outline}

## 5. Research Brief

{research}
"""


def save_report(report_markdown: str, topic: str, output_dir: Path) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = output_dir / f"{slugify(topic)}-{stamp}.md"
    path.write_text(report_markdown, encoding="utf-8")
    return path
