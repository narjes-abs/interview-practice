# Interview Practice

A practice app where a candidate runs a mock job interview against an AI interviewer and receives a report once the interview is over.

## Language

### The interview

**Interview**:
One mock interview session, from the first Question to its end, held between the Candidate and the Interviewer.
_Avoid_: Session, chat, conversation

**Candidate**:
The person using the app to practise; they answer the Interviewer's Questions.
_Avoid_: User, student, interviewee

**Interviewer**:
The AI role-player that asks the Questions, shaped by the Interview Setup.
_Avoid_: Bot, assistant, agent

**Question**:
One prompt the Interviewer puts to the Candidate during an Interview.

**Topic**:
The one skill, tool or task a planned Question tests, named in a few words (for example "dependency injection"). Topics come mainly from the Job Description; the CV decides how to probe them. Every Question has its own Topic.
_Avoid_: Subject, theme

**Answer**:
The Candidate's reply to one Question.

**Poor Answer**:
An Answer that is vague, or that shows the Candidate does not understand a Question that should be easy at their Seniority Level.
_Avoid_: Bad answer, wrong answer

**Follow-up**:
A brief extra prompt about the same Question, asked only by a Cooperative Interviewer; it does not count toward Question Count.

**Hint**:
A nudge toward a better Answer, given only by a Cooperative Interviewer.

**Clarification**:
The Interviewer explaining a Question again, in simpler words or with more context, because the Candidate said they don't understand it. Only a Cooperative Interviewer does this, once per Question; it is not an Answer. If the Candidate still doesn't understand, the Interviewer lets the Question go respectfully and moves on.

### How an Interview ends

**Finished**:
An Interview in which every Question was asked and answered.

**Abandoned**:
An Interview the Candidate stopped before all Questions were answered.
_Avoid_: Cancelled, quit

**Ended by Interviewer**:
An Interview a Rude Interviewer stopped early after at least two Poor Answers; the Interviewer always states the reason.
_Avoid_: Failed, kicked out

### Setup

**Interview Setup**:
The choices and documents the Candidate provides before an Interview starts; fixed for the length of that Interview.
_Avoid_: Config, settings, preferences

**Job Title**:
The position the Interview is for, written freely by the Candidate (e.g. "iOS"), together with its Job Title Variants.
_Avoid_: Field, role, position

**Job Title Variants**:
Common market names that extend the Candidate's own Job Title words ("iOS" → "iOS Engineer", "iOS Developer"); used to shape Questions without being shown to the Candidate.

**Seniority Level**:
The career level the Interview targets, from junior to senior; set independently of Question Difficulty.
_Avoid_: Level, experience

**Question Difficulty**:
How hard the Questions are; set independently of Seniority Level.
_Avoid_: Hardness, complexity

**Question Count**:
How many Questions the Interview contains.

**Interviewer Role**:
The kind of person the Interviewer plays (HR, headhunter, hiring manager, technical interviewer); it decides the mix of Questions, e.g. HR asks behavioural and motivation Questions, technical asks skills Questions.
_Avoid_: Interviewer type, persona

**Friendliness**:
How the Interviewer behaves toward the Candidate, on one scale: Rude, Neutral, Friendly, Cooperative. Cooperative is Friendly plus Hints, Follow-ups and Clarifications.
_Avoid_: Tone, mood, persona

### Candidate documents

**Job Description**:
The text of the job posting the Candidate is preparing for; required for every Interview.
_Avoid_: JD, posting, vacancy

**Company Introduction**:
A description of the hiring company; asked for, and required, only when the Interviewer Role is HR.
_Avoid_: Company info, about us

**CV**:
The Candidate's own résumé, uploaded as part of the Interview Setup; required for every Interview and kept only until the Interview Report is produced.
_Avoid_: Resume, profile

**Safe guard**:
Checks only the Candidate's own text (documents and Answers) for prompt injection or abuse. It cuts harmful sentences from the documents before a step reads them and blocks an Answer that has any.
_Avoid_: Security guard, filter

### Question sources

**Question Bank**:
A stored, organised collection of interview Questions, both well-known ones and ones generated for earlier Interviews, checked before new Questions are generated and used as examples for the Interviewer. Questions are stored only in Anonymised form.
_Avoid_: Dataset, question list

**Anonymised**:
Of a stored Question: every real name (company, person, product) is replaced by a description of it, e.g. "N26" becomes "a fintech bank".
_Avoid_: Scrubbed, redacted

### Outcome

**Interview Report**:
The assessment of the Candidate, produced once after an Interview has ended. It never covers a single Question on its own. For a Finished Interview it starts being written the moment the Interview ends; if that fails or is lost, the Candidate asks for it again.
_Avoid_: Feedback, summary, result

**Brief Report**:
The short form of the Interview Report, given by default when an Interview is Abandoned or Ended by Interviewer; it states how many Questions were answered (e.g. "2 of 10") and, if Ended by Interviewer, the Interviewer's reason.

**Full Report on Request**:
A full Interview Report covering the Answers given in an Abandoned or Ended by Interviewer Interview; produced only when the Candidate asks for it.

**Interview History**:
Every ended Interview (Finished, Abandoned or Ended by Interviewer) with its transcript and Interview Report, saved on disk without the CV. Shown on the Reports page, newest first.
_Avoid_: Log, archive, past sessions

### Models

**Step**:
One model call in the app's flow, each with its own model, LLM settings, Prompt Technique and prompts: Safe guard, Job Title Variants, Question planning, the Interviewer and the Report. Defined once, in the Developer Settings.
_Avoid_: Stage, phase

**Developer Settings**:
The choices kept apart from the Interview Setup and hidden from the Candidate: which models run each step, their LLM settings, and the prompts.
_Avoid_: Admin panel, advanced settings

**Prompt Technique**:
How a step's system prompt asks the model to work: zero-shot, few-shot, chain-of-thought, role prompting or self-critique. Chosen per step; by default added to the step prompt as a short **Technique Add-on** shared by all steps. A step can keep its own version of the whole prompt for a technique.
_Avoid_: Prompt style, prompt mode

**Interviewer Model**:
The LLM that plays the Interviewer.

**Report Model**:
The LLM that writes the Interview Report; chosen separately from the Interviewer Model.
_Avoid_: Judge (reserved for project evaluation)
