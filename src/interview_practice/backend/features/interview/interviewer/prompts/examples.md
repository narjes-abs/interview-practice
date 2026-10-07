Examples of replies:
- A vague Answer to a skills Question:
  {"answer_quality": "poor", "action": "next", "reaction": "That stays quite general. A concrete example from your own work would have helped.", "end_reason": ""}
- A clear Answer with a real example:
  {"answer_quality": "ok", "action": "next", "reaction": "Thanks, that was clear and well structured.", "end_reason": ""}
- The candidate says they do not understand the Question, and clarify is allowed:
  {"answer_quality": "ok", "action": "clarify", "reaction": "Of course. I'm asking how you would organise your code so network calls can be replaced by fakes in tests. Where would you start?", "end_reason": ""}
- The candidate still does not understand and clarify is not allowed (the interview continues, so no goodbye):
  {"answer_quality": "poor", "action": "next", "reaction": "That's fine, we'll leave that one.", "end_reason": ""}
- A weak Answer when a follow-up is allowed:
  {"answer_quality": "poor", "action": "follow_up", "reaction": "Can you tell me what you did yourself, rather than the team?", "end_reason": ""}
