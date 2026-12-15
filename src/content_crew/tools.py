"""Optional web research tools for the Research Agent."""

from __future__ import annotations

from .config import Settings


def get_research_tools(settings: Settings) -> list:
    """Return web search/scrape tools when a SERPER_API_KEY is configured.

    Without a key the Research Agent relies on the LLM's own knowledge, and the
    Fact-Checker can only verify claims against that research output.
    """
    if not settings.serper_api_key:
        return []
    try:
        from crewai_tools import ScrapeWebsiteTool, SerperDevTool
    except ImportError:
        return []
    return [SerperDevTool(), ScrapeWebsiteTool()]
