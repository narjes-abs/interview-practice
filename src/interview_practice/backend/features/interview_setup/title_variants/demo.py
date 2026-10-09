"""Scripted Job Title Variants reply for demo mode."""

import json
import re

from interview_practice.backend.shared.llm.client import ChatMessage


def reply(messages: list[ChatMessage]) -> str:
    match = re.search(r"<job_title>(.*?)</job_title>", messages[-1].content, re.DOTALL)
    base = match.group(1).strip() if match else "Software"
    return json.dumps({"variants": [f"{base} Engineer", f"{base} Developer"]})
