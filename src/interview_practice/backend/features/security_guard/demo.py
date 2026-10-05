"""Scripted guard reply for demo mode: the rule checks still run; the model check allows."""

import json

from interview_practice.backend.shared.llm.client import ChatMessage


def reply(messages: list[ChatMessage]) -> str:
    return json.dumps({"allowed": True, "reason": ""})
