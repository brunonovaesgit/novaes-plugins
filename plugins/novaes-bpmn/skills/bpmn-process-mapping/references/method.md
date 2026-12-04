# Method: from a blank page to a validated process

## The process sheet (fill before drawing)

| Field | Good answer looks like |
|---|---|
| Name | Verb + object: "Reimburse an expense", not "Reimbursement area". |
| Trigger | A concrete event: "Employee submits an expense report". |
| Outcomes | Every end state: "Paid", "Rejected", "Cancelled by employee". |
| Customer | Who receives the result: the employee. |
| Owner | One role accountable for the process end to end. |
| Roles | People, teams, systems and outside parties involved. |
| Boundaries | First and last step; what is out of scope (e.g. "accounting entries"). |
| Indicators | 1 to 3 numbers that show if the process is healthy (lead time, % rework, cost per case). |

## Interview questions (one-to-one, 30 to 45 minutes)

Ask about one real, recent case first ("tell me about the last request you handled"), then generalise.

1. What arrives on your desk / screen, and from whom?
2. What do you do with it, step by step? What system do you use?
3. What do you need that you sometimes don't have? What do you do then?
4. When do you send it back? To whom? How often?
5. What makes you wait? For how long, usually?
6. Who decides, and based on what? Is there a written rule?
7. How do you know you are done? Where does it go next?
8. What goes wrong most often? What would you change first?

Write down numbers when people give them (time, volume, % of cases), marked as their estimate.

## Workshop (60 to 90 minutes, people who do the work)

1. **5 min**: show the process sheet; agree on trigger and outcomes.
2. **20 min**: everyone writes steps on sticky notes (verb + object, one per note). Put them on a wall in order, happy path only. Park exceptions in a separate column.
3. **15 min**: place each note in a lane (who does it). Mark hand-offs.
4. **20 min**: take the exceptions column one by one: where does it branch off, how does it end or rejoin?
5. **10 min**: mark pain points with a different colour (waits, rework, double checks).
6. **10 min**: agree on who validates the diagram and when.

Photograph the wall or type the notes; they become the JSON model. Transcripts and notes can be given to Claude directly.

## Validation walk-through

Take 3 real cases: a simple one, a common exception, a rare one. For each, follow the diagram step by step out loud, as if moving a game piece along it: which path does it take at each gateway, where does it wait, how does it end. Every time someone says "actually, in this case we...", the diagram is missing something.

Signs the diagram is ready:

- People who do the work recognise their day in it.
- Every case you tried has a path and an end.
- Someone new could follow it without a guide.

## From AS-IS to TO-BE

1. Agree on the problem to solve (time? errors? cost? customer experience?). Pick the indicator.
2. Mark findings on the AS-IS: waits, hand-offs, loops, manual decisions, duplicate checks (the report lists them).
3. For each finding, generate options (see `improvement-patterns.md`); keep 2 or 3 per finding.
4. Draw the TO-BE with the chosen options. Keep the ids of unchanged steps.
5. Compare, then turn each change into a backlog item with a hypothesis and an indicator. Start with changes that are cheap and reversible.
6. After the change, measure the indicator again and update the diagram. A process diagram is a living document: keep the version and date in the sheet.
