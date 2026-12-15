"""Command-line entry point: python -m content_crew.main "Your topic"."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from .config import Settings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a researched article with CrewAI agents.")
    parser.add_argument("topic", help='e.g. "Impact of Artificial Intelligence in Healthcare"')
    parser.add_argument("--output-dir", type=Path, help="Where to save the report (default: outputs/)")
    parser.add_argument("--verbose", action="store_true", help="Show agent reasoning")
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    if args.output_dir:
        settings = replace(settings, output_dir=args.output_dir)
    if args.verbose:
        settings = replace(settings, verbose=True)

    from .crew import run_content_crew

    try:
        result = run_content_crew(args.topic, settings)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(f"Report saved to: {result.report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
