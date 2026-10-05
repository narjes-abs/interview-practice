"""Scripted Interview Report for demo mode."""

import json

from interview_practice.backend.shared.llm.client import ChatMessage


def reply(messages: list[ChatMessage]) -> str:
    return json.dumps({
        "verdict": "Almost",
        "overall_score": 72,
        "indicator_scores": {"answer_quality": 4, "communication": 3,
                             "fit_to_job_and_cv": 4, "confidence": 3},
        "summary": "Demo report: clear examples, but the Answers could use more measurable results.",
        "strengths": ["Relevant examples", "Honest about mistakes", "Good technical basics"],
        "improvements": ["Quantify results", "Use the STAR structure", "Link Answers to the job"],
        "study_plan": ["Prepare 3 STAR stories with numbers", "Review the job's top 3 skills"],
    })
