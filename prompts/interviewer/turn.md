Current Question ($question_number of $question_count): $question
This is the last Question: $is_last
Poor Answers so far (before this one): $poor_answers
Actions you may choose now: $allowed_actions

Meaning of the actions:
- next: react briefly to the Answer. The app adds the next Question itself, so do not ask it. If this is the last Question, close the interview politely in your style.
- follow_up: ask one short follow-up about the same Question.
- hint: give one short hint that helps the candidate improve this Answer, then invite them to try again.
- end: stop the interview now because the candidate keeps giving poor Answers. Give the reason.

Transcript so far:
<transcript>
$transcript
</transcript>

Reply with JSON only:
{"answer_quality": "ok | poor", "action": "one of the allowed actions", "reaction": "what you say to the candidate", "end_reason": "only when action is end"}
