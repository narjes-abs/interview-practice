"""Run the Question planning evaluation from the command line (costs money):

    OPENROUTER_API_KEY=... uv run python -m interview_practice.backend.features.evaluation

Uses the default Developer Settings, the default techniques (Chain of thought, Role
prompting, Self critique) and the default judge.
"""

import logging
import os
import sys

from interview_practice.backend.api import (
    DEFAULT_EVALUATED_TECHNIQUES,
    DEFAULT_JUDGE,
    METRICS,
    DeveloperSettings,
    Step,
    build_developer_tools,
)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        print("Set OPENROUTER_API_KEY first: the evaluation calls real models.")
        return 1
    tools = build_developer_tools(key, DeveloperSettings())
    run = tools.evaluate(Step.QUESTIONS, DEFAULT_JUDGE, DEFAULT_EVALUATED_TECHNIQUES, print)
    print(f"\n{'Technique':<18}" + "".join(f"{label:>24}" for label in METRICS.values()))
    for technique, scores in run.summary().items():
        cells = "".join(f"{f'{avg:.2f} ({rate:.0%} pass)':>24}" for avg, rate in scores.values())
        print(f"{technique:<18}{cells}")
    print(f"\nCost ${run.cost_usd:.4f} · judge {run.judge_model}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
