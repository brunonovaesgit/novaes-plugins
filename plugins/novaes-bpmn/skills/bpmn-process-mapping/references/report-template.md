# Process document and analysis: template

Write the document in the user's language, as Markdown. Fill each section from the model you built; never invent figures. Translate the headings.

## How to compute the analysis

Count from the model, element by element:

| Metric | How to count it |
|---|---|
| Activities | All tasks and sub-processes. |
| Done by people | User tasks + manual tasks. |
| Done by systems | Service, business rule and script tasks. |
| Notifications | Send tasks. |
| Decision points | Exclusive, inclusive and event-based gateways with 2+ outgoing flows. |
| Hand-offs between roles | For each activity (and each start or boundary event), follow its outgoing flows through gateways and intermediate events to the next activity; count each pair where the two are in different lanes. |
| Rework loops | Flows that go back to an earlier column (back edges). |
| Waiting points | Intermediate catch events, receive tasks and timer boundary events. |
| End states | End events. |
| Distinct paths | Count the ways from the start to an end, choosing one answer at each exclusive gateway; parallel branches count as one path. |
| Expected time per case | Only if the user gave times: sum over steps of (work + wait) × share of cases that pass through the step. Say it is an estimate. If there are parallel branches, say the real elapsed time tends to be lower. |

## Template

In the image line, put the diagram's real file name in place of `diagram.svg`, with no spaces in it.

```markdown
# Process document: <process name>

![Process diagram](diagram.svg)

## Process sheet

| Field | Value |
|---|---|
| Purpose | ... |
| Trigger (how it starts) | <start event names> |
| Possible outcomes | <end event names> |
| Customer of the process | ... |
| Process owner | ... |
| Roles involved | <lanes and external pools> |
| In scope | ... |
| Out of scope | ... |
| Indicators | ... |
| Version and date | ... |

Leave a row out if the user did not give that information and you did not mark it as an assumption.

## Steps

| # | Step | Who | Kind | Next |
|---|---|---|---|---|
| 1 | <start event> | <lane> | Start | 2 |
| 2 | <task> | <lane> | Person / System / Notification / Manual / Rule | 3 |
| 3 | <gateway question> | <lane> | Decision | Yes: 4, No: 7 |

Number the steps in diagram order: left to right by column, then top to bottom by lane. Skip merge gateways; "Next" points to the step after them.

## Analysis

### Summary
<table of the metrics above>

### Hand-offs
- <Role A> → <Role B> (from '<activity>' to '<activity>')

### Rework loops
- '<activity>' goes back to '<activity>'

### Waiting points
- <event or task>: <what it waits for>

### Manual decisions
- <gateway question>: decided by a person; check whether rules can decide the simple cases.

### Manual work to review for automation
- <user or manual task> (<lane>): check whether it is repetitive and rule-based. Leave out the requester's own request.

### Time per case
<table: step, work, wait, share of cases; then the expected time and the note> or: "Add work and waiting times per step to estimate the time per case."

### Diagram quality
<findings from the style-rules checklist that remain, or "No issues found.">
```

## AS-IS x TO-BE comparison

When redesigning, add a comparison document:

```markdown
# AS-IS x TO-BE: <process name>

## Metrics
| Metric | AS-IS | TO-BE | Change |
|---|---|---|---|

## Removed steps
## New steps
## Changed steps
- <step>: moved from '<role>' to '<role>'; now <kind> (was <kind>); renamed from '<old name>'

## Starting backlog
| Item | Hypothesis | Indicator to follow |
|---|---|---|
| Stop doing '<step>' | Removing this step reduces time and effort per case without hurting the outcome. | Expected time per case |
| Introduce '<step>' | This step improves the outcome, the speed or the control of the process. | <indicator> |
| Move '<step>' to <role> | The role that receives it can do it faster or with fewer hand-offs. | Hand-offs per case |
| Change how '<step>' is done (<kind>) | Doing it this way reduces manual effort and errors. | Share of cases handled by people |

_This backlog is a starting point drawn from the differences between the diagrams. Refine each item with the team: user story, acceptance criteria and target value of the indicator._
```

Match steps between AS-IS and TO-BE by name (case and spacing ignored).
