# The JSON process model

`bpmn_build.py` reads one JSON file per process. Only `nodes` and `flows` are required; everything else has defaults.

```json
{
  "process": { "id": "Reimbursement", "name": "Reimburse an expense" },
  "pool": "Example Company",
  "sheet": { "purpose": "...", "owner": "...", "kpis": ["..."] },
  "lanes": [ { "id": "employee", "name": "Employee" }, { "id": "manager", "name": "Manager" } ],
  "external": [ { "id": "bank", "name": "Bank", "position": "bottom" } ],
  "nodes": [ ... ],
  "flows": [ ... ],
  "messages": [ ... ],
  "annotations": [ ... ],
  "associations": [ ... ]
}
```

## Top level

| Field | Meaning |
|---|---|
| `process.id`, `process.name` | Identifier and name of the process. |
| `pool` | Name of the main pool (usually the organisation). |
| `sheet` | Optional process sheet used by the report: `purpose`, `trigger`, `outcomes`, `customer`, `owner`, `in_scope`, `out_scope`, `kpis` (list), `version`, `date`. `trigger` and `outcomes` default to the start and end event names. |
| `lanes` | Roles inside the main pool, top to bottom. Omit for a pool without lanes. |
| `external` | Outside parties drawn as empty ("black box") pools. `position`: `top` or `bottom` (alternates by default). |

## Nodes

Every node has `id`, `type`, `name` and `lane` (defaults to the first lane).

| `type` | Use for | Extra fields |
|---|---|---|
| `startEvent` | What triggers the process | `marker`: `message`, `timer`, `signal`, `conditional` |
| `endEvent` | An end state | `marker`: `message`, `error`, `terminate`, `signal`, `escalation` |
| `intermediateCatchEvent` | Waiting for something (time, message) | `marker` (required), `timer` (ISO 8601, e.g. `P2D`) |
| `intermediateThrowEvent` | Signalling something mid-way | `marker` |
| `boundaryEvent` | Deadline, error or message that interrupts or branches off a task | `attachedTo` (task id), `marker`, `interrupting` (default `true`), `timer` |
| `task` | Generic task (prefer a specific type) | |
| `userTask` | A person working in a system | |
| `manualTask` | A person, no system | |
| `serviceTask` | A system doing the work | |
| `sendTask` / `receiveTask` | Sending / waiting for a message | |
| `businessRuleTask` | A decision made by rules (decision table, score) | |
| `scriptTask` | An automated script | |
| `subProcess` | A group of steps detailed in another diagram (drawn collapsed) | `documentation` |
| `callActivity` | A reusable process called from here | |
| `exclusiveGateway` | Only one path (split) or wait for any one (merge) | name = the question |
| `parallelGateway` | All paths (split) or wait for all (join) | no name needed |
| `inclusiveGateway` | One or more paths | name = the question |
| `eventBasedGateway` | Whichever event happens first | followed by catch events |
| `dataObject` / `dataStore` | Documents and systems of record | link with `associations` |

Optional on any flow node:

- `metrics`: `{ "work_hours": 0.5, "wait_hours": 20, "share": 40 }`. Work time, waiting time before or during the step, and the share of cases (%) that pass through it. Used for "expected time per case". Use real figures or the user's estimates, never invented ones.
- `column` / `row`: pin the node in the layout. `column` is the horizontal position counted from the start event (0); `row` is the row inside the lane (0 is the top). Use only to fix a layout the automatic placement got wrong.

## Flows

```json
{ "from": "review", "to": "gwDecision" },
{ "from": "gwDecision", "to": "approve", "name": "Yes" }
```

- `id` is optional (generated).
- **Put the happy path first** for each source node: the layout keeps it on a straight line.
- Sequence flows stay inside the main pool. Never connect an external pool with a sequence flow.

## Messages

```json
{ "from": "customer", "to": "start", "name": "Application" },
{ "from": "notify", "to": "customer", "name": "Decision" }
```

One end must be an `external` pool, the other a node of the main pool.

## Annotations and associations

```json
"annotations": [ { "id": "n1", "text": "Done twice a day, at 10:00 and 16:00" } ],
"associations": [ { "from": "n1", "to": "review" }, { "from": "review", "to": "contract" } ]
```

An association links an annotation to a node, or a data object/store to a task (task to data = the task writes it; data to task = the task reads it).

## Checks before building

`bpmn_build.py` refuses a model with structural errors (unknown ids, flows into start events, message flows inside the same pool...). Run `--lint-only` to check without writing files.
