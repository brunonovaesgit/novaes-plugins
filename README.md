# Novaes plugins for Claude

Management methods, packaged as AI tools that teams can use the same day.

I am Bruno Novaes, a Squad Lead and Delivery Lead who has spent years helping teams in large Brazilian companies organise processes, delivery and portfolios. This repository is a Claude plugin marketplace where I publish that know-how as working tools: each plugin guides Claude through a proven method and produces files people use at work, not just advice.

## Plugins

| Plugin | What it does | Status |
|---|---|---|
| [novaes-bpmn](plugins/novaes-bpmn/README.md) | Map, review, analyse and redesign business processes in BPMN 2.0. Produces a standard `.bpmn` file, a clean diagram, a process document and an AS-IS x TO-BE comparison with an improvement backlog. | Available |
| [novaes-bpmn-studio](plugins/novaes-bpmn-studio/README.md) | The same method with a built-in engine (Python, standard library only) that lays out large diagrams, checks style rules and computes the analysis. Install one edition or the other, not both. | Available |

More plugins on process, delivery and portfolio management are on the way.

## Install

**Claude (web and desktop):** Customize > Plugins > Add > Add marketplace, enter `brunonovaesgit/novaes-plugins`, then install the plugins you want.

**Claude Code:**

```bash
claude plugin marketplace add brunonovaesgit/novaes-plugins
claude plugin install novaes-bpmn@novaes          # or novaes-bpmn-studio@novaes
```

**From a file:** download the plugin `.zip` from the [releases page](https://github.com/brunonovaesgit/novaes-plugins/releases) and upload it in Customize > Plugins > Add > Upload plugin.

## Principles

- **Useful on day one.** Every plugin delivers files in standard formats that open in the tools companies already use.
- **Method first.** The plugin follows a method a practitioner would follow; AI speeds it up, it does not replace judgment.
- **Private by default.** No network calls, no telemetry, no connectors. The Studio engine runs locally in Claude's environment.
- **Honest output.** No invented steps, numbers or facts; assumptions are marked as such.

## Contact

Bruno Novaes · [GitHub](https://github.com/brunonovaesgit)

## License

MIT. See [LICENSE](LICENSE).
