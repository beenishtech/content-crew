"""Tasks executed by the crew, in order. {topic} is filled in by Crew.kickoff."""

from __future__ import annotations

from crewai import Task

from .report import FACT_CHECK_DELIMITER

# Order matters: results are mapped back to these keys by position.
TASK_ORDER = ["research", "outline", "draft", "edit", "seo"]


def build_tasks(agents: dict) -> list[Task]:
    research = Task(
        name="research",
        description=(
            "Research the topic: {topic}.\n"
            "Collect key facts, statistics, trends, benefits, risks and expert "
            "viewpoints. For every important claim, record its source or say "
            "'source unverified'. Finish with a 'Key Findings' list."
        ),
        expected_output=(
            "A structured research brief in Markdown with sections: Overview, "
            "Key Findings (bulleted), Statistics and Evidence (with sources), "
            "Risks and Open Questions."
        ),
        agent=agents["research"],
    )

    outline = Task(
        name="outline",
        description=(
            "Using the research brief, define the target audience for an article "
            "on {topic} and create a detailed outline. Group the research into "
            "logical sections and note which findings belong in each section."
        ),
        expected_output=(
            "Markdown containing: Target Audience (who and why), Article Goal, "
            "and an outline with an introduction, 4-6 body sections (each with "
            "bullet points of what to cover) and a conclusion."
        ),
        agent=agents["strategist"],
        context=[research],
    )

    draft = Task(
        name="draft",
        description=(
            "Write a full article on {topic} following the outline and using only "
            "facts found in the research brief. Use a clear title, an engaging "
            "introduction, section headings, and a conclusion. Aim for 800-1200 words."
        ),
        expected_output="The complete article in Markdown, starting with a H1 title.",
        agent=agents["writer"],
        context=[research, outline],
    )

    edit = Task(
        name="edit",
        description=(
            "Review the draft for clarity, grammar and consistency, and check "
            "every factual claim against the research brief. Fix problems, "
            "remove or soften unsupported claims, and keep the author's structure.\n"
            f"Your answer must have two parts separated by a line containing "
            f"exactly: {FACT_CHECK_DELIMITER}\n"
            "Part 1: the full corrected article in Markdown.\n"
            "Part 2: fact-check notes - a bullet list of claims checked, whether "
            "each is supported by the research, and what you changed."
        ),
        expected_output=(
            f"The corrected article, then a line '{FACT_CHECK_DELIMITER}', then "
            "the fact-check notes."
        ),
        agent=agents["editor"],
        context=[research, draft],
    )

    seo = Task(
        name="seo",
        description=(
            "Based on the edited article, produce SEO metadata for {topic}. "
            "Respond with ONLY a JSON object with these keys: "
            '"seo_title" (max 60 characters), '
            '"meta_description" (max 160 characters), '
            '"keywords" (list of 6-10 strings), '
            '"suggested_headings" (list of H2/H3 heading suggestions).'
        ),
        expected_output="A single valid JSON object, no extra text.",
        agent=agents["seo"],
        context=[edit],
    )

    return [research, outline, draft, edit, seo]
