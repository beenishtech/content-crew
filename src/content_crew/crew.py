"""Assemble and run the content crew."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from crewai import LLM, Crew, Process

from .agents import build_agents
from .config import Settings, validate_topic
from .report import build_report, parse_seo, save_report, split_editor_output
from .tasks import TASK_ORDER, build_tasks
from .tools import get_research_tools

# Temporary provider problems: worth waiting and trying again (or switching model).
RETRYABLE_MARKERS = (
    "503",
    "unavailable",
    "high demand",
    "overloaded",
    "429",
    "rate limit",
    "ratelimit",
    "resource_exhausted",
    "timeout",
    "timed out",
)


@dataclass
class ContentResult:
    topic: str
    research: str
    outline: str
    draft: str
    article: str
    fact_check_notes: str
    seo: dict = field(default_factory=dict)
    report_markdown: str = ""
    report_path: Path | None = None


def is_retryable(exc: BaseException) -> bool:
    text = f"{type(exc).__name__} {exc}".lower()
    return any(marker in text for marker in RETRYABLE_MARKERS)


def build_crew(settings: Settings, model: str | None = None) -> Crew:
    llm = LLM(model=model or settings.model, temperature=settings.temperature)
    agents = build_agents(llm, research_tools=get_research_tools(settings))
    tasks = build_tasks(agents)
    return Crew(
        agents=list(agents.values()),
        tasks=tasks,
        process=Process.sequential,
        verbose=settings.verbose,
    )


def kickoff_with_retries(topic: str, settings: Settings, sleep=time.sleep):
    """Run the crew; on 503/429-type errors wait and retry, then try fallback models."""
    models = [settings.model, *settings.fallback_models]
    last_exc: Exception | None = None

    for model in models:
        for attempt in range(1, settings.max_retries + 1):
            try:
                return build_crew(settings, model).kickoff(inputs={"topic": topic})
            except Exception as exc:
                if not is_retryable(exc):
                    raise
                last_exc = exc
                print(f"[retry] {model} attempt {attempt}/{settings.max_retries} failed: {exc}")
                if attempt < settings.max_retries:
                    sleep(settings.retry_delay * attempt)
        print(f"[retry] giving up on {model}")

    raise RuntimeError(
        "The AI provider is overloaded or rate-limited right now. "
        "Please wait a few minutes and try again, or set MODEL_FALLBACKS in .env."
    ) from last_exc


def run_content_crew(topic: str, settings: Settings | None = None) -> ContentResult:
    """Run all five agents for `topic` and return the assembled result."""
    settings = settings or Settings.from_env()
    topic = validate_topic(topic)

    output = kickoff_with_retries(topic, settings)

    raw = {name: task.raw for name, task in zip(TASK_ORDER, output.tasks_output, strict=False)}
    missing = [name for name in TASK_ORDER if name not in raw]
    if missing:
        raise RuntimeError(f"Crew did not return output for: {', '.join(missing)}")

    article, notes = split_editor_output(raw["edit"])
    seo = parse_seo(raw["seo"])
    report = build_report(
        topic=topic,
        research=raw["research"],
        outline=raw["outline"],
        article=article,
        fact_check_notes=notes,
        seo=seo,
    )
    path = save_report(report, topic, settings.output_dir)

    return ContentResult(
        topic=topic,
        research=raw["research"],
        outline=raw["outline"],
        draft=raw["draft"],
        article=article,
        fact_check_notes=notes,
        seo=seo,
        report_markdown=report,
        report_path=path,
    )