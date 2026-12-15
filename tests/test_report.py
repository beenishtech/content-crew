import sys
import types
from datetime import datetime

import pytest

from content_crew.config import MAX_TOPIC_LENGTH, Settings, validate_topic
from content_crew.report import (
    FACT_CHECK_DELIMITER,
    build_report,
    parse_seo,
    save_report,
    slugify,
    split_editor_output,
)


@pytest.fixture(autouse=True)
def no_dotenv_file(monkeypatch):
    """Never read the developer's real .env file during tests."""
    fake = types.ModuleType("dotenv")
    fake.load_dotenv = lambda *args, **kwargs: None
    monkeypatch.setitem(sys.modules, "dotenv", fake)


def test_slugify():
    assert slugify("Impact of AI in Healthcare!") == "impact-of-ai-in-healthcare"
    assert slugify("???") == "report"


def test_split_editor_output_with_delimiter():
    article, notes = split_editor_output(f"# Title\nBody\n{FACT_CHECK_DELIMITER}\n- claim ok")
    assert article == "# Title\nBody"
    assert notes == "- claim ok"


def test_split_editor_output_without_delimiter():
    article, notes = split_editor_output("# Only article")
    assert article == "# Only article"
    assert "No fact-check notes" in notes


def test_parse_seo_plain_json():
    seo = parse_seo(
        '{"seo_title": "T", "meta_description": "D", "keywords": ["a"], "suggested_headings": ["H"]}'
    )
    assert seo["seo_title"] == "T"
    assert seo["keywords"] == ["a"]


def test_parse_seo_code_fence_and_prose():
    text = 'Here you go:\n```json\n{"seo_title": "T", "keywords": ["x", "y"]}\n```'
    seo = parse_seo(text)
    assert seo["seo_title"] == "T"
    assert seo["keywords"] == ["x", "y"]
    assert seo["suggested_headings"] == []  # default filled in


def test_parse_seo_invalid_returns_defaults():
    seo = parse_seo("not json at all")
    assert seo["seo_title"] == ""
    assert seo["keywords"] == []


def test_build_report_contains_all_sections():
    report = build_report(
        topic="AI in Healthcare",
        research="RESEARCH",
        outline="OUTLINE",
        article="ARTICLE",
        fact_check_notes="NOTES",
        seo={
            "seo_title": "My Title",
            "meta_description": "Desc",
            "keywords": ["ai"],
            "suggested_headings": ["H2"],
        },
        generated_at=datetime(2026, 12, 15, 12, 0),
    )
    for expected in ["# Content Report: AI in Healthcare", "2026-12-15 12:00", "My Title", "- ai", "- H2",
                     "ARTICLE", "NOTES", "OUTLINE", "RESEARCH"]:
        assert expected in report


def test_save_report_writes_file(tmp_path):
    path = save_report("# hi", "AI in Healthcare", tmp_path / "out")
    assert path.exists()
    assert path.read_text(encoding="utf-8") == "# hi"
    assert path.name.startswith("ai-in-healthcare-")


def test_validate_topic():
    assert validate_topic("  AI   in   Healthcare ") == "AI in Healthcare"
    with pytest.raises(ValueError):
        validate_topic("   ")
    with pytest.raises(ValueError):
        validate_topic("x" * (MAX_TOPIC_LENGTH + 1))


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("MODEL", "some/model")
    monkeypatch.setenv("TEMPERATURE", "0.1")
    monkeypatch.setenv("VERBOSE", "true")
    monkeypatch.delenv("SERPER_API_KEY", raising=False)
    settings = Settings.from_env()
    assert settings.model == "some/model"
    assert settings.temperature == 0.1
    assert settings.verbose is True
    assert settings.serper_api_key is None


def test_settings_fallbacks_and_retry_from_env(monkeypatch):
    monkeypatch.setenv("MODEL_FALLBACKS", "a/one, b/two ,")
    monkeypatch.setenv("MAX_RETRIES", "5")
    monkeypatch.setenv("RETRY_DELAY", "1.5")
    settings = Settings.from_env()
    assert settings.fallback_models == ("a/one", "b/two")
    assert settings.max_retries == 5
    assert settings.retry_delay == 1.5