"""The five CrewAI agents."""

from __future__ import annotations

from crewai import Agent


def build_agents(llm, research_tools: list | None = None) -> dict[str, Agent]:
    common = {"llm": llm, "allow_delegation": False, "verbose": False}

    research = Agent(
        role="Senior Research Analyst",
        goal="Collect accurate, relevant information about {topic} and identify the key findings.",
        backstory=(
            "You are a meticulous analyst who gathers facts, statistics, trends and "
            "expert viewpoints. You always note where each claim comes from and "
            "clearly mark anything you are unsure about."
        ),
        tools=research_tools or [],
        **common,
    )

    strategist = Agent(
        role="Content Strategist",
        goal="Turn the research on {topic} into a clear outline for a defined target audience.",
        backstory=(
            "You plan content that readers actually finish. You decide who the "
            "article is for, what they need to learn, and how to order sections "
            "so the story flows logically."
        ),
        **common,
    )

    writer = Agent(
        role="Content Writer",
        goal="Write an engaging, well-structured article on {topic} using the research and outline.",
        backstory=(
            "You are a skilled writer who turns dense research into clear, "
            "readable prose. You follow the outline closely and never invent "
            "facts that are not in the research."
        ),
        **common,
    )

    editor = Agent(
        role="Editor and Fact-Checker",
        goal=(
            "Improve clarity, grammar and consistency of the article, and verify "
            "factual claims against the research."
        ),
        backstory=(
            "You are a rigorous editor. You fix language issues, remove "
            "inconsistencies, and flag or correct every claim that the research "
            "does not support."
        ),
        **common,
    )

    seo = Agent(
        role="SEO Specialist",
        goal="Create search-optimised metadata and heading suggestions for the final article on {topic}.",
        backstory=(
            "You understand search intent and on-page SEO. You write titles and "
            "descriptions that are accurate, compelling and within length limits."
        ),
        **common,
    )

    return {
        "research": research,
        "strategist": strategist,
        "writer": writer,
        "editor": editor,
        "seo": seo,
    }
