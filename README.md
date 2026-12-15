# AI Content Research & Generation Platform (CrewAI)

Enter a topic such as **"Impact of Artificial Intelligence in Healthcare"**. Five AI agents collaborate, in order, to research it, plan it, write it, edit and fact-check it, and optimise it for search. The result is one Markdown report.

## The agents

| # | Agent | Job |
|---|-------|-----|
| 1 | Research Agent | Collects information and identifies key findings (web search if `SERPER_API_KEY` is set) |
| 2 | Content Strategist | Defines the target audience, creates the outline, organises research into sections |
| 3 | Content Writer | Writes the structured article from research + outline |
| 4 | Editor & Fact-Checker | Reviews clarity, grammar, consistency; checks claims against the research |
| 5 | SEO Agent | SEO title, meta description, keywords, suggested headings (JSON) |

The agents run as a sequential `Crew`; each task receives the earlier outputs as context.

The final report (`outputs/<topic>-<timestamp>.md`) contains: SEO package, final article, fact-check notes, strategy/outline, research brief.

## Project layout

```
app.py                      Streamlit web UI
src/content_crew/
  agents.py                 the 5 agents
  tasks.py                  the 5 tasks (+ their context wiring)
  crew.py                   builds the Crew and runs it
  report.py                 splits editor output, parses SEO JSON, builds/saves the report
  config.py, tools.py       settings and optional search tools
  main.py                   CLI
tests/                      unit tests (no API key or network needed)
Dockerfile
.github/workflows/ci-cd.yml CI/CD pipeline
```

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env        # add your OPENAI_API_KEY (or ANTHROPIC_API_KEY + MODEL)

# Web UI
PYTHONPATH=src streamlit run app.py

# or CLI
PYTHONPATH=src python -m content_crew.main "Impact of Artificial Intelligence in Healthcare"
```

## Tests

```bash
pytest
ruff check .
```

Tests replace `crewai` with a fake module, so they run without keys or network.

## Docker

```bash
docker build -t content-crew .
docker run -p 8501:8501 --env-file .env content-crew
```

## CI/CD pipeline

Defined in `.github/workflows/ci-cd.yml`.

| Event | What runs |
|-------|-----------|
| Pull request to `main` | Lint (ruff) + tests on Python 3.11 and 3.12 + Docker build check |
| Merge/push to `main` | Same checks, then publish image to GitHub Container Registry and trigger deployment |

**Making "every approved update" real** - one-time GitHub setup:

1. *Settings -> Branches -> Add rule for `main`*: require a pull request, require at least 1 approval, and require the status checks **Lint and test** and **Docker image builds** to pass.
2. *Settings -> Environments -> `production`*: optionally add required reviewers for a manual deploy gate.
3. *Settings -> Secrets*: add `DEPLOY_HOOK_URL` (e.g. a Render / Railway deploy hook for the GHCR image). Without it, the image is still published but no deploy is triggered.
4. Add your `OPENAI_API_KEY` (and optional `SERPER_API_KEY`) in the hosting platform's environment settings, not in the repo.
