"""A scripted stand-in for the LLM, so the whole app can be tried (and tested) without an API key.

It recognises each step by its system prompt and returns valid, plausible JSON.
"""

import json
import re

from interview_practice.core.llm import ChatMessage, LLMResponse, LLMSettings

DEMO_MODEL = "demo/scripted"

_DEMO_QUESTIONS = [
    ("behavioural", "Tell me about a project where you had to learn something new quickly."),
    ("technical", "Walk me through how you would debug a problem that only happens in production."),
    ("situational", "What would you do if a deadline you committed to was going to slip?"),
    ("motivation", "What in this job description made you want to apply?"),
    ("behavioural", "Describe a time you disagreed with a colleague and how you resolved it."),
    ("technical", "Explain a technical trade-off you made recently and why."),
    ("situational", "How would you approach your first 90 days in this role?"),
    ("behavioural", "Tell me about a mistake you made and what you learned from it."),
    ("motivation", "Where do you want to grow in the next two years?"),
    ("technical", "How do you make sure your work is tested before it ships?"),
]


def _reply(text: str) -> LLMResponse:
    return LLMResponse(text=text, model=DEMO_MODEL, prompt_tokens=0, completion_tokens=0)


def _last_answer(user: str) -> str:
    answers = re.findall(r"Candidate: (.*)", user)
    return answers[-1] if answers else ""


class DemoLLMClient:
    def complete(self, messages: list[ChatMessage], settings: LLMSettings) -> LLMResponse:
        system = messages[0].content
        user = messages[-1].content
        if "security filter" in system:
            return _reply(json.dumps({"allowed": True, "reason": ""}))
        if "job-market names" in system:
            title = re.search(r"<job_title>(.*?)</job_title>", user, re.DOTALL)
            base = (title.group(1).strip() if title else "Engineer")
            return _reply(json.dumps({"variants": [f"{base} Engineer", f"{base} Developer"]}))
        if "Prepare exactly" in user:
            count = int(re.search(r"exactly (\d+)", user).group(1))
            questions = [{"text": text, "kind": kind, "anonymised": text}
                         for kind, text in (_DEMO_QUESTIONS * 2)[:count]]
            return _reply(json.dumps({"questions": questions}))
        if "interviewer in a mock job interview" in system:
            return _reply(json.dumps(self._interviewer_turn(user)))
        if "report at the end" in system:
            return _reply(json.dumps({
                "verdict": "Almost",
                "overall_score": 72,
                "indicator_scores": {"answer_quality": 4, "communication": 3,
                                     "fit_to_job_and_cv": 4, "confidence": 3},
                "summary": "Demo report: clear examples, but the Answers could use more measurable results.",
                "strengths": ["Relevant examples", "Honest about mistakes", "Good technical basics"],
                "improvements": ["Quantify results", "Use the STAR structure", "Link Answers to the job"],
                "study_plan": ["Prepare 3 STAR stories with numbers", "Review the job's top 3 skills"],
            }))
        return _reply("{}")

    @staticmethod
    def _interviewer_turn(user: str) -> dict:
        allowed = re.search(r"Actions you may choose now: (.*)", user).group(1)
        poor = len(_last_answer(user).split()) < 6
        if poor and "end" in allowed:
            action = "end"
        elif poor and "hint" in allowed:
            action = "hint"
        else:
            action = "next"
        reaction = {
            "end": "That's not enough. We'll stop here.",
            "hint": "Try giving a concrete example: what was the situation and what did you do?",
            "next": "Thank you." if not poor else "That was quite short.",
        }[action]
        return {"answer_quality": "poor" if poor else "ok", "action": action,
                "reaction": reaction,
                "end_reason": "Several Answers were too vague for this level." if action == "end" else ""}
