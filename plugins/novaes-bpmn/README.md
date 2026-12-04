# BPMN Process Mapper by Novaes

Map a business process with Claude and get files you can use at work the same day:

- a **BPMN 2.0 file** (`.bpmn`) with layout, which opens in [demo.bpmn.io](https://demo.bpmn.io), Camunda Modeler and other BPMN 2.0 tools;
- a **clean diagram** (SVG, black and white, print friendly);
- a **process document**: process sheet, every step with who does it, and an analysis of hand-offs, waits, rework loops, manual decisions and automation candidates, with expected time per case when you give step times;
- for redesigns, an **AS-IS x TO-BE comparison** with a starting improvement backlog.

Example diagrams made with this plugin: [expense reimbursement](https://github.com/brunonovaesgit/novaes-plugins/blob/main/docs/images/novaes-bpmn-reimbursement.png) and [vacation approval](https://github.com/brunonovaesgit/novaes-plugins/blob/main/docs/images/novaes-bpmn-vacation.png).

## Use it

Describe a process, paste a procedure, or attach meeting notes, a transcript or a document, and ask Claude to map it. Claude asks only for what is missing (trigger, outcomes, roles, boundaries), models the process, lays it out with fixed rules, checks it against BPMN style rules, walks real cases through it with you and delivers the files.

You can also:

- attach an existing `.bpmn` (exported from Camunda, bpmn.io, Bizagi, Signavio and similar tools) and ask for a review;
- ask Claude to improve a process: it analyses the current version, proposes options with gains and risks, draws the TO-BE you choose and compares both.

Commands (Cowork and Claude Code): `/novaes-bpmn:map-process`, `/novaes-bpmn:review-diagram`, `/novaes-bpmn:redesign-process`. In chat, just ask.

Claude talks and writes the documents in your language.

## How it works

The plugin is a skill: a process analyst's method (scope, happy path, exceptions, validation, analysis, redesign), exact layout rules, a BPMN 2.0 template with a complete valid example, drawing rules for the diagram and templates for the documents. Claude follows them to write every file.

A Studio edition with a built-in layout and analysis engine, for large processes, is available from the author's marketplace at [github.com/brunonovaesgit/novaes-plugins](https://github.com/brunonovaesgit/novaes-plugins).

## Data

The plugin only adds instructions for Claude. It makes no network calls, uses no connectors and sends nothing anywhere. Your process descriptions and files stay in your conversation.

## License

MIT. See [LICENSE](LICENSE).
