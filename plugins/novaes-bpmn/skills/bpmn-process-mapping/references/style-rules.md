# Review checklist for a BPMN diagram

Use in this order: correctness first, then clarity, then improvement.

## Correct (the diagram says what happens)

- [ ] At least one start event and one end event per process level.
- [ ] Every element can be reached from a start; every path reaches an end.
- [ ] Sequence flows stay inside one pool; communication across pools uses message flows.
- [ ] Parallel splits are joined by a parallel gateway (or end separately on purpose).
- [ ] No task receives several flows directly (use a merge gateway).
- [ ] No task has several outgoing flows unless they really run in parallel.
- [ ] Boundary events have a marker and the right interrupting / non-interrupting style.
- [ ] Message flows connect different pools only.

## Clear (anyone can read it without a guide)

- [ ] Activities named verb + object; no single-word tasks.
- [ ] Splitting exclusive/inclusive gateways have a question; every outgoing flow has an answer.
- [ ] End events named by end state.
- [ ] Lanes are roles, consistently named.
- [ ] Happy path on a straight line, left to right.
- [ ] Few crossing lines; no line through a box.
- [ ] One screen or one page: about 30 elements; otherwise sub-processes.
- [ ] Same level of detail across the diagram.
- [ ] Version, date and owner recorded.

## Worth improving (where the process loses time or quality)

- [ ] Hand-offs between roles (each one adds waiting and risk of loss).
- [ ] Loops back to earlier steps (rework).
- [ ] Waiting points with no deadline or reminder.
- [ ] Decisions made by people on simple, repetitive cases.
- [ ] Checks repeated by different roles.
- [ ] Customers asked for the same information twice.

## Common mistakes and the fix

| Mistake | Fix |
|---|---|
| Gateway named "Check documents" | A task "Check documents", then a gateway "Documents complete?" |
| Lane per person ("Maria") | Lane per role ("Credit analyst") |
| Sequence flow into the customer pool | Message flow; the customer is an external pool |
| Process with no end on the rejection path | End event "Request rejected" |
| Everything in one giant diagram | Level 1 overview with collapsed sub-processes; detail each one apart |
| Flowchart boxes for decisions ("Approved?" as a task) | Exclusive gateway with labelled answers |
