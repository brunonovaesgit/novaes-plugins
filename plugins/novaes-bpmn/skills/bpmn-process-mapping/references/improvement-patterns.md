# Improvement patterns: from AS-IS to TO-BE

Each pattern: the signal in the AS-IS, the change, how it looks in BPMN, and the risk to weigh. Offer options; the team decides.

| Pattern | Signal in the AS-IS | Change | In the TO-BE diagram | Risk / cost |
|---|---|---|---|---|
| Remove the step | A step nobody uses the output of; a "just in case" check | Stop doing it | Task removed | Check with control/compliance that it is not required |
| Parallelise | Independent checks in sequence | Run them at the same time | Parallel split and join | Both checks always run (cost per case) |
| Rules decide the simple cases | A person decides cases that follow a clear rule | Business rule decides; people handle exceptions | Business rule task + exclusive gateway; user task only on one path | Rule quality; monitor the share sent to people |
| Fewer hand-offs | Work moves between roles several times | Give the step to whoever has the information | Task moves to another lane | Training; workload in the receiving role |
| Prevent rework at the source | Loops back to the requester for missing data | Validate at entry (mandatory fields, checklist) | Validation at the start; loop removed or rarer | Longer first step |
| Deadline and reminder | Waits with no limit | Timer with reminder or escalation | Non-interrupting boundary timer | Reminder fatigue |
| Automatic notification | People tell the customer about status | System notifies | Send task in the system lane; message flow | Message quality and channel |
| Self-service | The customer asks for status or sends data by e-mail | Portal or app | Message flows from the customer straight to a system step | Adoption |
| Batch to flow | Work waits for a daily or weekly batch | Process as it arrives | Timer start replaced by message start | System load |
| Single source of truth | Same data typed in several systems | One system of record | Data store shared by tasks | Integration effort |

## Turning changes into a backlog

For each change write: the item (what will change), the hypothesis (why it improves the process), the indicator (how we will know) and the target. `process_compare.py` drafts this table from the difference between the AS-IS and TO-BE models; the team refines the wording, acceptance criteria and target values.

Start with changes that are cheap, reversible and close to the bottleneck. Measure before and after.
