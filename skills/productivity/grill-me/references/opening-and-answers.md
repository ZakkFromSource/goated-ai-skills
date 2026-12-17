# Opening And Answers

Use this reference when opening a grill, when a description could name more
than one problem, and when wording a question or judging a reply.

## Open With A Hypothesis

Open with one line that states what the user wants and how sure you are:

```markdown
Hypothesis: <topic and what the user wants, in one line> (confidence <n>%; missing: <pieces>)
```

The hypothesis replaces a separate restatement of the topic. Below about 70%,
name the missing pieces that hold the number down, so the user sees what the
first questions are for. At 70% or above, omit `missing`.

## List Candidate Problems When The Description Is Ambiguous

When the description could name more than one problem, list two or three
candidates on the next line. Give each one the sign that tells it apart: a
symptom, a fact, or a goal the user can confirm.

```markdown
Candidates: <problem>, told apart by <sign>; <problem>, told apart by <sign>
```

For "the export is broken": wrong columns, told apart by a file that downloads
with bad contents; a stopped nightly job, told apart by no new files after the
scheduled time; a timeout, told apart by failures only on large data sets.
Recommend the candidate whose sign matches what the user already said, and go
deeper on it.

Skip the list when one reading is clear, such as when the user names the
failure and its evidence.

## Word Each Question So "Yes" Accepts The Recommendation

A plain "yes" should accept the recommended option, so a short reply is a real
decision.

| Instead of | Ask |
| --- | --- |
| Weekly or monthly? | Keep the weekly cadence, as recommended? |
| Which export is failing? | Is it the nightly job that stopped producing files? |

The explanation before the question still names every option and its cost.

## Probe Answers That Sound Like What One Should Want

Buzzwords and deference to convention ("best practice", "whatever is
standard", "it should scale") can stand in for a preference the user has not
stated. Ask what they would want if they did not have to justify it, then
compare that answer with the first one.

## Treat A Vague Reply As Not Yet A Yes

"Whatever you think", "sounds good", and silence do not settle a decision.

- Ask the yes-or-no question again, once, in its shortest form.
- If the reply is still vague, record the recommendation as provisional, never
  as settled, and name it in the brief's provisional decisions.
- A provisional default may advance only a reversible, low-risk choice; a
  high-risk decision waits for an explicit answer.
