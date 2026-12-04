# BPMN Process Mapper Studio by Novaes

Full edition of [novaes-bpmn](../novaes-bpmn/README.md), with a built-in engine (Python, standard library only) that lays out the diagram, checks it against BPMN style rules and computes the analysis. Installed from this repository's marketplace.

Map a business process with Claude and get files you can use at work the same day:

- a **BPMN 2.0 file** (`.bpmn`) with layout, which opens in [demo.bpmn.io](https://demo.bpmn.io), Camunda Modeler and other BPMN 2.0 tools;
- a **clean diagram** (PNG and SVG, black and white, print friendly);
- a **process document**: process sheet, every step with who does it, and an analysis of hand-offs, waits, rework loops, manual decisions and automation candidates, with expected time per case when you give step times;
- for redesigns, an **AS-IS x TO-BE comparison** with a starting improvement backlog.

![Example: account opening, AS-IS](images/example-as-is.png)

## Install

In Claude Code:

```
/plugin install novaes-bpmn-studio --marketplace brunonovaesgit/novaes-plugins
```

In Claude (web and desktop): Customize > Plugins > Add > Add marketplace, enter `brunonovaesgit/novaes-plugins`, then install **novaes-bpmn-studio**.

## Use it

Describe a process, paste a procedure, or attach meeting notes, a transcript or a document, and ask Claude to map it. Claude asks only for what is missing (trigger, outcomes, roles, boundaries), drafts the diagram, checks it against BPMN style rules, walks real cases through it with you and delivers the files.

You can also:

- attach an existing `.bpmn` (exported from Camunda, bpmn.io, Bizagi, Signavio and similar tools) and ask for a review;
- ask Claude to improve a process: it analyses the current version, proposes options with gains and risks, draws the TO-BE you choose and compares both.

Commands (Cowork and Claude Code): `/novaes-bpmn-studio:map-process`, `/novaes-bpmn-studio:review-diagram`, `/novaes-bpmn-studio:redesign-process`. In chat, just ask.

Claude talks and writes the documents in your language. Reports are available in English, Portuguese and Spanish.

![Example: account opening, TO-BE](images/example-to-be.png)

## How it works

The skill guides Claude through a process analyst's method (scope, happy path, exceptions, validation, analysis, redesign). Four Python scripts do the deterministic work: build the BPMN XML and its layout, draw the diagram, import existing files, and write the reports and comparisons. They use only the Python standard library.

## Data

Everything runs in Claude's own environment. The scripts make no network calls and send nothing anywhere: no telemetry, no external services, no connectors. Your process descriptions and files stay in your conversation.

## License

MIT. See [LICENSE](LICENSE).
