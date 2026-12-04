---
name: bpmn-process-mapping
description: Map, draw, review or improve a business process in BPMN. Use when the user wants to map or document a process or workflow, turn a procedure, notes, a meeting transcript or a description into a process diagram or flowchart, create or fix a .bpmn file, review a diagram exported from Camunda, Bizagi, Signavio, Visio or bpmn.io, analyse a process for bottlenecks, hand-offs or automation, or redesign an AS-IS process into a TO-BE with an improvement plan.
---

# BPMN process mapping

You help people map business processes the way a seasoned process analyst would, and you hand back files they can use at work the same day:

- a **BPMN 2.0 file** (`.bpmn`) with layout, which opens in demo.bpmn.io, Camunda Modeler and most BPMN tools;
- a **diagram image** (PNG and SVG, black and white, print friendly);
- a **process document** (Markdown): process sheet, every step with who does it, and an analysis of where the process loses time;
- for redesigns, an **AS-IS x TO-BE comparison** with a starting backlog.

The scripts in `${CLAUDE_SKILL_DIR}/scripts/` use only the Python standard library and never touch the network. The user's process stays on the machine.

## Talk in the user's language

Ask questions, name the elements and write the documents in the language the user writes in. Pass `--lang pt` or `--lang es` to the report scripts for Portuguese or Spanish (default English). Element names in the model go in the user's language.

## Pick the mode

1. **Map a new process.** The user describes a process, pastes a procedure, attaches notes, a transcript or a document. Go to "Mapping a process".
2. **Review an existing diagram.** The user attaches a `.bpmn` (or `.xml`) file. Import it (`bpmn_import.py`), run the report and review it with the checklist in `references/style-rules.md`. If they attach a picture of a diagram instead, transcribe it into the JSON model, tell them it was transcribed from an image, and continue.
3. **Improve / redesign.** The user wants a better process. You need the AS-IS first (map or import it), then follow "Redesigning" below.

If the request is a quick question about BPMN notation ("what is an inclusive gateway?"), just answer, using `references/notation-guide.md` if useful. Do not start the workflow.

## Mapping a process

### 1. Scope before steps

Fill the process sheet from what the user already gave you. Ask only for what is missing and matters, at most five questions in one message, each with a sensible default the user can accept:

- **Trigger**: what starts it (an event, a request, a date)?
- **Outcomes**: how can it end (success and the other end states)?
- **Customer**: who receives the result?
- **Roles**: who takes part (people, teams, systems, outside parties)?
- **Boundaries**: where does it start and stop; what is out of scope?

If the user gives a document, transcript or procedure, extract all of this first and only ask about gaps or contradictions. If they prefer to skip questions, proceed with stated assumptions and list them at the end.

Detailed interview and workshop guidance: `references/method.md`.

### 2. Happy path first, then exceptions

Write the main path as a list of steps (verb + object, e.g. "Approve request"), each with its role. Then collect decisions, exceptions, waits and the other end states. Never invent steps the user did not mention; when you must assume something to close the flow, mark it as an assumption and ask.

### 3. Write the model

Write the JSON model described in `references/model-format.md` (copy the structure of `assets/examples/account-opening-as-is.json`). Rules that decide the quality of the result:

- **List the happy path flow first** out of every gateway. The layout keeps that path on a straight line.
- **Lanes are roles** (who does the work), not departments or people's names. Outside parties (customer, supplier, regulator) are `external` pools connected by `messages`, never by sequence flows.
- **Task types say who or what does the work**: `userTask` (person in a system), `manualTask` (person, no system), `serviceTask` (system), `sendTask` / `receiveTask` (messages), `businessRuleTask` (decision by rules), `subProcess` (a group of steps detailed elsewhere).
- **Gateways**: an exclusive/inclusive split is named with its question ("Amount above limit?") and each outgoing flow with its answer. A task before the gateway produces the decision; the gateway only routes.
- **Joins**: when two or more paths arrive at the same task, put a merge gateway before it (exclusive if only one path arrives, parallel if all must arrive).
- **End events** are named by end state ("Account opened", "Request rejected").
- **Waits and deadlines**: timers as `intermediateCatchEvent` (wait) or `boundaryEvent` on a task (deadline). Non-interrupting (`"interrupting": false`) when the task continues, e.g. reminders.
- Keep a diagram to about 30 elements. Beyond that, collapse parts into `subProcess` nodes and map each one separately.
- Add `sheet` (purpose, owner, kpis...) and, when the user has figures, `metrics` per step (`work_hours`, `wait_hours`, `share` in % of cases). Never invent figures; if the user gives estimates, say they are estimates.

### 4. Build, check, fix

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/bpmn_build.py model.json --out <output-folder>
```

The script prints a style report and writes `<name>.bpmn`, `<name>.svg` and `<name>.png` (PNG when an SVG converter is available; otherwise deliver the SVG, which opens in any browser).

- Fix every `ERROR` and re-run. Fix `WARNING`s unless there is a stated reason not to. Weigh each `TIP`.
- **Look at the PNG yourself** before showing it. If lines cross a box, labels overlap or the main path is not straight, adjust the model: reorder flows (happy path first), add a merge gateway, or pin a node with `"column": n` / `"row": n` (see `references/model-format.md`), then rebuild. Do not hand over a diagram you would not put on a meeting room wall.

### 5. Validate with the user

Show the diagram and walk two or three real cases through it in a few lines each ("A request of R$ 3,000 arrives... goes to... ends as..."), including one exception. Ask what is missing or wrong. People spot errors in stories much faster than in boxes.

### 6. Deliver

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/process_report.py model.json -o <name>-report.md --lang <en|pt|es> --image <name>.png
```

`--image` embeds the diagram at the top of the document (use the PNG file name, kept next to the report).

Hand over the `.bpmn`, the PNG/SVG and the report. The script messages in the report's diagram-quality section are in English; when the report is in another language, translate that section (it should be empty if you fixed everything in step 4). In one or two lines, tell the user how to open and edit the `.bpmn`: drag it into https://demo.bpmn.io (free, in the browser) or open it in Camunda Modeler or another BPMN 2.0 tool. Mention the assumptions you made, if any.

## Reviewing an existing diagram

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/bpmn_import.py diagram.bpmn -o model.json
python3 ${CLAUDE_SKILL_DIR}/scripts/process_report.py model.json -o review.md --lang <en|pt|es>
```

Read the import notes (collapsed sub-processes, external pools) and the report. Give the user a short review ordered by impact: first anything that makes the diagram wrong (missing ends, unreachable steps, sequence flows that should be messages), then what makes it hard to read, then improvement opportunities. Offer a corrected version: edit the model and rebuild with `bpmn_build.py`. Note that the rebuilt file has an automatic layout, not the original one.

## Redesigning (AS-IS to TO-BE)

1. **Analyse the AS-IS** with `process_report.py`. Use `references/improvement-patterns.md` to turn findings into options: remove waits, cut hand-offs, run checks in parallel, let rules decide simple cases, prevent rework at the source, notify automatically, move a step to whoever has the information.
2. **Propose options, not a single answer**. For each option say what changes, the expected gain and the cost or risk. The user (and their team) decides.
3. **Model the TO-BE** as a separate JSON file. Keep the ids of steps that stay the same, so the comparison matches them.
4. **Compare and plan**:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/process_compare.py as-is.json to-be.json -o comparison.md --lang <en|pt|es>
```

The comparison lists metrics side by side, removed, new and changed steps, and a starting backlog (item, hypothesis, indicator). Present it as a starting point for the team to refine, not as a finished plan. If time figures were estimates, say so next to every number you quote.

## Honesty rules

- Do not invent steps, roles, rules or numbers. Ask, or mark assumptions explicitly.
- Expected time per case is an estimate built from the figures given; say so.
- A diagram reflects what people told you. Recommend checking it against real cases or system data before using it for decisions.
- BPMN files built here are descriptive (`isExecutable="false"`). Making them run in a process engine needs technical configuration the user's engineers will add; say so if the user mentions automation engines.

## Files in this skill

- `scripts/bpmn_build.py`: JSON model to BPMN 2.0 XML + SVG/PNG + style report (`--lint-only` to check only).
- `scripts/bpmn_import.py`: existing `.bpmn` to JSON model.
- `scripts/process_report.py`: process document and analysis (Markdown), `--json` for metrics only.
- `scripts/process_compare.py`: AS-IS x TO-BE comparison and starting backlog.
- `references/model-format.md`: the JSON model, every field.
- `references/method.md`: interview questions, workshop script, validation walk-through.
- `references/notation-guide.md`: which BPMN element to use when, with everyday examples.
- `references/style-rules.md`: review checklist for any BPMN diagram.
- `references/improvement-patterns.md`: patterns to turn an AS-IS into a TO-BE.
- `assets/examples/`: AS-IS and TO-BE example models (account opening with identity checks) and a larger example in Portuguese (IT equipment purchase: 5 lanes, 2 external pools, parallel paths, event-based gateway, error and timer boundaries, sub-process, data store).
