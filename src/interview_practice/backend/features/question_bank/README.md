# Question Bank

- `seed/*.json` (next to this README): well-known, Anonymised Questions, committed and reviewed. Written from LLM knowledge (no web search).
- `cache/generated.json`: Questions generated during Interviews, saved only in Anonymised form. Ignored by git, and may be lost when the host restarts.

Question fields: `text`, `role` (an Interviewer Role or `any`), `seniority`, `difficulty`, `kind` (behavioural, motivation, technical, situational), `job_keywords` (empty = any Job Title).
