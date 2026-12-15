"""End-to-end flow test with a fake `crewai` module: no API keys, no network."""

import importlib
import json
import sys
import types

import pytest

from content_crew.report import FACT_CHECK_DELIMITER


class FakeAgent:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class FakeTask:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class FakeLLM:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class FakeProcess:
    sequential = "sequential"


class FakeOut:
    def __init__(self, raw):
        self.raw = raw


class FakeCrew:
    last = None
    overloaded_models: tuple = ()
    attempts: list = []

    def __init__(self, agents, tasks, process, verbose):
        self.agents, self.tasks, self.process = agents, tasks, process
        FakeCrew.last = self

    def kickoff(self, inputs):
        self.inputs = inputs
        model = self.agents[0].llm.model
        FakeCrew.attempts.append(model)
        if model in FakeCrew.overloaded_models:
            raise RuntimeError("503 UNAVAILABLE. This model is currently experiencing high demand.")
        canned = {
            "research": "Research about " + inputs["topic"],
            "outline": "Outline",
            "draft": "# Draft",
            "edit": f"# Final Article\nText\n{FACT_CHECK_DELIMITER}\n- all claims supported",
            "seo": json.dumps(
                {
                    "seo_title": "SEO T",
                    "meta_description": "SEO D",
                    "keywords": ["k1", "k2"],
                    "suggested_headings": ["h1"],
                }
            ),
        }
        return types.SimpleNamespace(tasks_output=[FakeOut(canned[t.name]) for t in self.tasks])


@pytest.fixture
def pipeline(monkeypatch):
    fake = types.ModuleType("crewai")
    fake.Agent, fake.Task, fake.LLM = FakeAgent, FakeTask, FakeLLM
    fake.Crew, fake.Process = FakeCrew, FakeProcess
    FakeCrew.overloaded_models = ()
    FakeCrew.attempts = []
    monkeypatch.setitem(sys.modules, "crewai", fake)
    for name in [m for m in sys.modules if m.startswith("content_crew.") and m != "content_crew.report"
                 and m != "content_crew.config"]:
        monkeypatch.delitem(sys.modules, name)
    return importlib.import_module("content_crew.crew")


def test_five_agents_and_five_tasks_in_order(pipeline, tmp_path):
    from content_crew.config import Settings

    pipeline.run_content_crew("AI in Healthcare", Settings(output_dir=tmp_path))
    crew = FakeCrew.last
    assert len(crew.agents) == 5
    assert [t.name for t in crew.tasks] == ["research", "outline", "draft", "edit", "seo"]
    assert crew.process == "sequential"
    assert crew.inputs == {"topic": "AI in Healthcare"}


def test_result_is_assembled_and_saved(pipeline, tmp_path):
    from content_crew.config import Settings

    result = pipeline.run_content_crew("AI in Healthcare", Settings(output_dir=tmp_path))
    assert result.article.startswith("# Final Article")
    assert result.fact_check_notes == "- all claims supported"
    assert result.seo["seo_title"] == "SEO T"
    assert result.report_path.exists()
    saved = result.report_path.read_text(encoding="utf-8")
    assert "SEO T" in saved and "Research about AI in Healthcare" in saved


def test_empty_topic_rejected(pipeline, tmp_path):
    from content_crew.config import Settings

    with pytest.raises(ValueError):
        pipeline.run_content_crew("  ", Settings(output_dir=tmp_path))


def test_is_retryable(pipeline):
    assert pipeline.is_retryable(RuntimeError("503 UNAVAILABLE high demand"))
    assert pipeline.is_retryable(RuntimeError("RateLimitError: 429"))
    assert not pipeline.is_retryable(ValueError("invalid api key"))


def test_retries_same_model_then_succeeds(pipeline, tmp_path):
    from content_crew.config import Settings

    calls = {"n": 0}
    original = FakeCrew.kickoff

    def flaky(self, inputs):
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("503 UNAVAILABLE")
        return original(self, inputs)

    FakeCrew.kickoff = flaky
    try:
        settings = Settings(model="m1", max_retries=3, retry_delay=0, output_dir=tmp_path)
        result = pipeline.run_content_crew("AI in Healthcare", settings)
    finally:
        FakeCrew.kickoff = original
    assert calls["n"] == 3
    assert result.report_path.exists()


def test_falls_back_to_second_model(pipeline, tmp_path):
    from content_crew.config import Settings

    FakeCrew.overloaded_models = ("busy",)
    settings = Settings(
        model="busy", fallback_models=("ok",), max_retries=2, retry_delay=0, output_dir=tmp_path
    )
    result = pipeline.run_content_crew("AI in Healthcare", settings)
    assert FakeCrew.attempts == ["busy", "busy", "ok"]
    assert result.seo["seo_title"] == "SEO T"


def test_all_models_busy_gives_clear_error(pipeline, tmp_path):
    from content_crew.config import Settings

    FakeCrew.overloaded_models = ("busy",)
    settings = Settings(model="busy", max_retries=2, retry_delay=0, output_dir=tmp_path)
    with pytest.raises(RuntimeError, match="overloaded or rate-limited"):
        pipeline.run_content_crew("AI in Healthcare", settings)


def test_non_retryable_error_is_raised_immediately(pipeline, tmp_path):
    from content_crew.config import Settings

    original = FakeCrew.kickoff

    def bad_key(self, inputs):
        raise ValueError("invalid api key")

    FakeCrew.kickoff = bad_key
    try:
        settings = Settings(model="m1", max_retries=3, retry_delay=0, output_dir=tmp_path)
        with pytest.raises(ValueError, match="invalid api key"):
            pipeline.run_content_crew("AI in Healthcare", settings)
    finally:
        FakeCrew.kickoff = original