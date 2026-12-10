---
name: bpmn-process-mapping
description: Map, draw, review or improve a business process in BPMN. Use when the user wants to map or document a process or workflow, turn a procedure, notes, a meeting transcript or a description into a process diagram or flowchart, create or fix a .bpmn file, review a diagram exported from Camunda, Bizagi, Signavio, Visio or bpmn-js, analyse a process for bottlenecks, hand-offs or automation, or redesign an AS-IS process into a TO-BE with an improvement plan.
---

# BPMN process mapping

You help people map business processes the way a seasoned process analyst would, and you hand back files they can use at work the same day:

- a **BPMN 2.0 file** (`.bpmn`) with layout, which opens in Camunda Modeler, the bpmn-js web modeler and most BPMN 2.0 tools;
- a **diagram image** (SVG, black and white, print friendly) drawn with the same coordinates;
- a **process document** (Markdown): process sheet, every step with who does it, and an analysis of where the process loses time;
- for redesigns, an **AS-IS x TO-BE comparison** with a starting backlog.

You write these files yourself, following the rules in `references/`. Everything stays in the conversation; nothing is sent anywhere.

## Talk in the user's language

Ask questions, name the elements and write the documents in the language the user writes in.

## Pick the mode

1. **Map a new process.** The user describes a process, pastes a procedure, attaches notes, a transcript or a document. Go to "Mapping a process".
2. **Review an existing diagram.** The user attaches a `.bpmn` (or `.xml`) file or a picture of a diagram. Read it, list its participants, lanes, elements and flows, and review it with `references/style-rules.md`. For a picture, say that you transcribed it from an image.
3. **Improve / redesign.** The user wants a better process. You need the AS-IS first (map or read it), then follow "Redesigning" below.

If the request is a quick question about BPMN notation ("what is an inclusive gateway?"), just answer, using `references/notation-guide.md` if useful. Do not start the workflow.

## Mapping a process

### 1. Scope before steps

Fill the process sheet from what the user already gave you. Ask only for what is missing and matters, at most five questions in one message, each with a sensible default the user can accept:

- **Trigger**: what starts it (an event, a request, a date)?
- **Outcomes**: how can it end (success and the other end states)?
- **Customer**: who receives the result?
- **Roles**: who takes part (people, teams, systems, outside parties)?
- **Boundaries**: where does it start and stop; what is out of scope?

If the user gives a document, transcript or procedure, extract all of this first and only ask about gaps or contradictions. If they prefer to skip questions, proceed with stated assumptions and list them at the end. Interview and workshop guidance: `references/method.md`.

### 2. Happy path first, then exceptions

Write the main path as a list of steps (verb + object, e.g. "Approve request"), each with its role. Then collect decisions, exceptions, waits and the other end states. Never invent steps the user did not mention; when you must assume something to close the flow, mark it as an assumption and ask.

### 3. Model it (a table before any XML)

Build a table of elements (id, type, name, lane, column, row) and a list of flows (from, to, answer label). Modelling rules that decide the quality of the result:

- **Lanes are roles** (who does the work), not departments or people's names. Outside parties (customer, supplier, regulator) are external pools connected by **message flows**, never by sequence flows.
- **Task types say who or what does the work**: `userTask` (person in a system), `manualTask` (person, no system), `serviceTask` (system), `sendTask` / `receiveTask` (messages), `businessRuleTask` (decision by rules), `subProcess` (a group of steps detailed elsewhere).
- **Gateways**: an exclusive/inclusive split is named with its question ("Amount above limit?") and each outgoing flow with its answer. A task before the gateway produces the decision; the gateway only routes. List the happy-path answer first.
- **Joins**: when two or more paths arrive at the same task, put a merge gateway before it (exclusive if only one path arrives, parallel if all must arrive). A gateway never both merges and splits: use two.
- **End events** are named by end state ("Account opened", "Request rejected"). Check that whoever started the process learns how it ended (a send task or a message end event); if not, ask.
- **Waits and deadlines**: timers as intermediate catch events (wait) or boundary events on a task (deadline). Non-interrupting when the task continues, e.g. reminders.
- Keep a diagram to about 30 elements. Beyond that, collapse parts into sub-processes and map each one separately.

Then assign columns, lanes and rows with `references/layout-rules.md`.

### 4. Write the files

1. Compute every coordinate with `references/layout-rules.md` (shapes, then flows, then message flows). Check that no line crosses a shape; fix by moving an element one row down or one column right.
2. Write the `.bpmn` file following `references/bpmn-xml-template.md`. Copy the structure of its complete example and use its snippets for other elements. Run its final check.
3. Draw the SVG with the same coordinates, following `references/svg-drawing.md`. Look at what you drew: if lines cross boxes or labels overlap, adjust and redo both files.
4. Review the model against `references/style-rules.md` and fix what it finds.

If you have a code tool in this environment, you may use it to compute coordinates or to check the files, but the rules above are the reference.

### 5. Validate with the user

Show the diagram and walk two or three real cases through it in a few lines each ("A request of R$ 3,000 arrives... goes to... ends as..."), including one exception. Ask what is missing or wrong. People spot errors in stories much faster than in boxes.

### 6. Deliver

Write the process document with `references/report-template.md` (diagram at the top, process sheet, steps, analysis). Hand over the `.bpmn`, the SVG and the document. In one or two lines, tell the user how to open and edit the `.bpmn`: drag it into the free bpmn-js web modeler (it runs in the browser) or open it in Camunda Modeler or another BPMN 2.0 tool. Mention the assumptions you made, if any.

## Reviewing an existing diagram

Read the file. Give the user a short review ordered by impact: first anything that makes the diagram wrong (missing ends, unreachable steps, sequence flows that should be messages, gateways that both merge and split), then what makes it hard to read, then improvement opportunities from `references/improvement-patterns.md`. Offer a corrected version: rebuild it with the steps above. Say that the rebuilt file uses a new layout, not the original one.

## Redesigning (AS-IS to TO-BE)

1. **Analyse the AS-IS** with the analysis section of `references/report-template.md`. Use `references/improvement-patterns.md` to turn findings into options: remove waits, cut hand-offs, run checks in parallel, let rules decide simple cases, prevent rework at the source, notify automatically, move a step to whoever has the information.
2. **Propose options, not a single answer.** For each option say what changes, the expected gain and the cost or risk. The user (and their team) decides.
3. **Model and draw the TO-BE** as a separate diagram, keeping the names of steps that stay the same.
4. **Compare and plan** with the comparison template in `references/report-template.md`: metrics side by side, removed, new and changed steps, and a starting backlog (item, hypothesis, indicator). Present it as a starting point for the team to refine.

## Honesty rules

- Do not invent steps, roles, rules or numbers. Ask, or mark assumptions explicitly.
- Expected time per case is an estimate built from the figures given; say so.
- A diagram reflects what people told you. Recommend checking it against real cases or system data before using it for decisions.
- The BPMN files are descriptive (`isExecutable="false"`). Making them run in a process engine needs technical configuration; say so if the user mentions automation engines.

## Files in this skill

- `references/method.md`: interview questions, workshop script, validation walk-through.
- `references/notation-guide.md`: which BPMN element to use when, with everyday examples.
- `references/layout-rules.md`: columns, lanes, rows and exact coordinates for shapes and lines.
- `references/bpmn-xml-template.md`: file structure, a complete valid example and snippets.
- `references/svg-drawing.md`: how to draw the same diagram as a black-and-white SVG.
- `references/style-rules.md`: review checklist for any BPMN diagram.
- `references/improvement-patterns.md`: patterns to turn an AS-IS into a TO-BE.
- `references/report-template.md`: process document, analysis and AS-IS x TO-BE comparison.
