#!/usr/bin/env python3
"""
process_report.py - write a process document and an analysis report (Markdown)
from a JSON process model.

The document is the kind of thing a company keeps next to the diagram: what the
process is for, who owns it, how it starts and ends, and every step with who does
it. The analysis points at where to look for improvements: hand-offs between
roles, rework loops, waiting points, manual decisions and automation candidates.
When steps carry time and volume figures, it also estimates the expected time
per case.

Python standard library only. No network access.

Usage:
  python3 process_report.py model.json [-o report.md] [--lang en|pt|es]
  python3 process_report.py model.json --json      (metrics only, as JSON)
"""
import argparse
import json
import os
import sys
from collections import defaultdict, deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpmn_build import load, structural_errors, style_report, layout, TASKS, GATEWAYS, EVENTS, DATA  # noqa: E402

T = {
    "en": dict(
        doc="Process document", sheet="Process sheet", field="Field", value="Value",
        purpose="Purpose", trigger="Trigger (how it starts)", outcomes="Possible outcomes", customer="Customer of the process",
        owner="Process owner", roles="Roles involved", in_scope="In scope", out_scope="Out of scope",
        kpis="Indicators", version="Version", date="Date", steps="Steps", n="#", step="Step", who="Who",
        kind="Kind", nxt="Next", analysis="Analysis", summary="Summary", metric="Metric", count="Count",
        m_steps="Activities", m_human="Done by people", m_system="Done by systems", m_notify="Notifications",
        m_decisions="Decision points", m_handoffs="Hand-offs between roles", m_loops="Rework loops",
        m_waits="Waiting points", m_ends="End states", m_paths="Distinct paths start to end",
        m_longest="Longest path (activities)", handoffs="Hand-offs", loops="Rework loops", waits="Waiting points",
        auto="Manual work to review for automation", decisions="Manual decisions", style="Diagram quality",
        time="Time per case", t_step="Step", t_work="Work", t_wait="Wait", t_share="Share of cases",
        t_expected="Expected time per case", t_note="Expected time = sum of (work + wait) x share of cases that pass through each step. It is an estimate; check it against real data.", t_par="Steps on parallel paths are added up, so the real elapsed time tends to be lower.",
        none="None found.", no_issues="No issues found.", from_="from", to="to", via="via", why="Why",
        k_human="Person", k_system="System", k_send="Notification", k_receive="Wait for message",
        k_manual="Manual (no system)", k_rule="Business rule", k_script="Script", k_sub="Sub-process",
        k_call="Reusable process", k_task="Task", k_xor="Decision (one path)", k_and="Parallel split/join",
        k_or="Decision (one or more paths)", k_evgw="Wait for first event", k_start="Start", k_end="End",
        k_catch="Wait", k_throw="Signal/notify", k_boundary="Exception",
        why_human="done by a person: check whether it is repetitive and rule-based", why_task="type not specified", why_manual="manual work outside systems",
        why_decision="decision taken by a person; check whether rules can decide simple cases",
        loop_txt="goes back to", wait_timer="timer", wait_msg="waits for a message", wait_task="waits to receive",
        boundary_txt="exception on", no_metrics="Add `metrics` (work_hours, wait_hours, share) to steps to estimate time per case.",
        hours="h"),
    "pt": dict(
        doc="Documento do processo", sheet="Ficha do processo", field="Campo", value="Valor",
        purpose="Objetivo", trigger="Gatilho (como começa)", outcomes="Resultados possíveis", customer="Cliente do processo",
        owner="Dono do processo", roles="Papéis envolvidos", in_scope="Dentro do escopo", out_scope="Fora do escopo",
        kpis="Indicadores", version="Versão", date="Data", steps="Etapas", n="#", step="Etapa", who="Quem",
        kind="Tipo", nxt="Próxima", analysis="Análise", summary="Resumo", metric="Métrica", count="Quantidade",
        m_steps="Atividades", m_human="Feitas por pessoas", m_system="Feitas por sistemas", m_notify="Notificações",
        m_decisions="Pontos de decisão", m_handoffs="Passagens de bastão entre papéis", m_loops="Laços de retrabalho",
        m_waits="Pontos de espera", m_ends="Estados finais", m_paths="Caminhos distintos do início ao fim",
        m_longest="Caminho mais longo (atividades)", handoffs="Passagens de bastão", loops="Laços de retrabalho",
        waits="Pontos de espera", auto="Trabalho manual para avaliar automação", decisions="Decisões manuais", style="Qualidade do diagrama",
        time="Tempo por caso", t_step="Etapa", t_work="Trabalho", t_wait="Espera", t_share="% dos casos",
        t_expected="Tempo esperado por caso", t_note="Tempo esperado = soma de (trabalho + espera) x % dos casos que passam por cada etapa. É uma estimativa; confira com dados reais.", t_par="Etapas em caminhos paralelos são somadas, então o tempo corrido real tende a ser menor.",
        none="Nenhum encontrado.", no_issues="Nenhum problema encontrado.", from_="de", to="para", via="em", why="Por quê",
        k_human="Pessoa", k_system="Sistema", k_send="Notificação", k_receive="Espera mensagem",
        k_manual="Manual (fora de sistema)", k_rule="Regra de negócio", k_script="Script", k_sub="Subprocesso",
        k_call="Processo reutilizável", k_task="Tarefa", k_xor="Decisão (um caminho)", k_and="Paralelo (divide/junta)",
        k_or="Decisão (um ou mais caminhos)", k_evgw="Espera o primeiro evento", k_start="Início", k_end="Fim",
        k_catch="Espera", k_throw="Sinaliza/avisa", k_boundary="Exceção",
        why_human="feita por pessoa: verifique se é repetitiva e baseada em regras", why_task="tipo não especificado", why_manual="trabalho manual fora de sistema",
        why_decision="decisão tomada por pessoa; verifique se regras podem decidir os casos simples",
        loop_txt="volta para", wait_timer="tempo", wait_msg="espera mensagem", wait_task="espera receber",
        boundary_txt="exceção em", no_metrics="Inclua `metrics` (work_hours, wait_hours, share) nas etapas para estimar o tempo por caso.",
        hours="h"),
    "es": dict(
        doc="Documento del proceso", sheet="Ficha del proceso", field="Campo", value="Valor",
        purpose="Objetivo", trigger="Disparador (cómo empieza)", outcomes="Resultados posibles", customer="Cliente del proceso",
        owner="Dueño del proceso", roles="Roles involucrados", in_scope="Dentro del alcance", out_scope="Fuera del alcance",
        kpis="Indicadores", version="Versión", date="Fecha", steps="Pasos", n="#", step="Paso", who="Quién",
        kind="Tipo", nxt="Siguiente", analysis="Análisis", summary="Resumen", metric="Métrica", count="Cantidad",
        m_steps="Actividades", m_human="Hechas por personas", m_system="Hechas por sistemas", m_notify="Notificaciones",
        m_decisions="Puntos de decisión", m_handoffs="Traspasos entre roles", m_loops="Ciclos de retrabajo",
        m_waits="Puntos de espera", m_ends="Estados finales", m_paths="Caminos distintos de inicio a fin",
        m_longest="Camino más largo (actividades)", handoffs="Traspasos", loops="Ciclos de retrabajo",
        waits="Puntos de espera", auto="Trabajo manual para evaluar automatización", decisions="Decisiones manuales", style="Calidad del diagrama",
        time="Tiempo por caso", t_step="Paso", t_work="Trabajo", t_wait="Espera", t_share="% de casos",
        t_expected="Tiempo esperado por caso", t_note="Tiempo esperado = suma de (trabajo + espera) x % de casos que pasan por cada paso. Es una estimación; contrástela con datos reales.", t_par="Los pasos en caminos paralelos se suman, así que el tiempo real transcurrido tiende a ser menor.",
        none="Ninguno.", no_issues="No se encontraron problemas.", from_="de", to="a", via="en", why="Por qué",
        k_human="Persona", k_system="Sistema", k_send="Notificación", k_receive="Espera mensaje",
        k_manual="Manual (fuera de sistema)", k_rule="Regla de negocio", k_script="Script", k_sub="Subproceso",
        k_call="Proceso reutilizable", k_task="Tarea", k_xor="Decisión (un camino)", k_and="Paralelo (divide/une)",
        k_or="Decisión (uno o más caminos)", k_evgw="Espera el primer evento", k_start="Inicio", k_end="Fin",
        k_catch="Espera", k_throw="Señala/avisa", k_boundary="Excepción",
        why_human="hecha por persona: verifique si es repetitiva y basada en reglas", why_task="tipo no especificado", why_manual="trabajo manual fuera de sistemas",
        why_decision="decisión tomada por persona; verifique si reglas pueden decidir los casos simples",
        loop_txt="vuelve a", wait_timer="tiempo", wait_msg="espera mensaje", wait_task="espera recibir",
        boundary_txt="excepción en", no_metrics="Agregue `metrics` (work_hours, wait_hours, share) a los pasos para estimar el tiempo por caso.",
        hours="h"),
}

KIND = {"userTask": "k_human", "serviceTask": "k_system", "sendTask": "k_send", "receiveTask": "k_receive",
        "manualTask": "k_manual", "businessRuleTask": "k_rule", "scriptTask": "k_script", "subProcess": "k_sub",
        "callActivity": "k_call", "task": "k_task", "exclusiveGateway": "k_xor", "parallelGateway": "k_and",
        "inclusiveGateway": "k_or", "eventBasedGateway": "k_evgw", "startEvent": "k_start", "endEvent": "k_end",
        "intermediateCatchEvent": "k_catch", "intermediateThrowEvent": "k_throw", "boundaryEvent": "k_boundary"}


def analyse(m):
    nodes = {n["id"]: n for n in m["nodes"]}
    lane_name = {l["id"]: (l.get("name") or l["id"]) for l in m["lanes"]}
    flow_nodes = [n for n in m["nodes"] if n["type"] not in DATA]
    succ, pred = defaultdict(list), defaultdict(list)
    for f in m["flows"]:
        succ[f["from"]].append(f)
        pred[f["to"]].append(f)
    boundary_of = defaultdict(list)
    for n in flow_nodes:
        if n["type"] == "boundaryEvent":
            boundary_of[n["attachedTo"]].append(n["id"])

    # back edges (rework loops)
    back, state = [], {}

    def dfs(u):
        state[u] = 1
        for f in succ[u]:
            v = f["to"]
            if state.get(v) == 1:
                back.append(f)
            elif state.get(v) is None:
                dfs(v)
        for b in boundary_of[u]:
            if state.get(b) is None:
                dfs(b)
        state[u] = 2
    sys.setrecursionlimit(10000)
    for n in flow_nodes:
        if n["type"] == "startEvent" and state.get(n["id"]) is None:
            dfs(n["id"])

    # hand-offs: sequence flows whose activity-level source and target sit in different lanes
    # hand-offs: from one activity (or exception) to the next activity, through gateways and events
    def next_work(u, seen=None):
        seen = seen or set()
        out = []
        for f in succ[u]:
            v = f["to"]
            if v in seen:
                continue
            seen.add(v)
            if nodes[v]["type"] in TASKS:
                out.append(v)
            elif nodes[v]["type"] != "endEvent":
                out.extend(next_work(v, seen))
        return out
    handoffs, seen_pairs = [], set()
    sources = [n for n in flow_nodes if n["type"] in TASKS or n["type"] in ("startEvent", "boundaryEvent")]
    for a in sources:
        for v in next_work(a["id"]):
            b = nodes[v]
            if a["lane"] != b["lane"] and (a["id"], v) not in seen_pairs:
                seen_pairs.add((a["id"], v))
                handoffs.append((lane_name[a["lane"]], lane_name[b["lane"]], a.get("name") or a["id"], b.get("name") or b["id"]))

    waits = []
    for n in flow_nodes:
        if n["type"] == "intermediateCatchEvent":
            waits.append((n, "wait_timer" if n.get("marker") == "timer" else "wait_msg"))
        elif n["type"] == "receiveTask":
            waits.append((n, "wait_task"))
        elif n["type"] == "boundaryEvent" and n.get("marker") == "timer":
            waits.append((n, "boundary"))

    start_lanes = {n["lane"] for n in flow_nodes if n["type"] == "startEvent"}
    first_steps = set()
    for n in flow_nodes:
        if n["type"] == "startEvent":
            for f in succ[n["id"]]:
                first_steps.add(f["to"])
    auto = []
    for n in flow_nodes:
        if n["id"] in first_steps and n["lane"] in start_lanes and len(m["lanes"]) > 1:
            continue   # the requester's own request is not work to automate

        if n["type"] == "userTask":
            auto.append((n, "why_human"))
        elif n["type"] == "manualTask":
            auto.append((n, "why_manual"))
        elif n["type"] == "task":
            auto.append((n, "why_task"))

    decisions = []
    for n in flow_nodes:
        if n["type"] in ("exclusiveGateway", "inclusiveGateway") and len(succ[n["id"]]) > 1:
            before = [nodes[f["from"]] for f in pred[n["id"]]]
            if any(b["type"] in ("userTask", "manualTask", "task") for b in before):
                decisions.append(n)

    # paths (bounded enumeration over the DAG without back edges)
    back_ids = {f["id"] for f in back}
    starts = [n["id"] for n in flow_nodes if n["type"] == "startEvent"]
    count_paths, longest = 0, 0
    memo = {}

    def walk(u):
        if u in memo:
            return memo[u]
        outs = [f for f in succ[u] if f["id"] not in back_ids]
        extra = [b for b in boundary_of[u]]
        steps_here = 1 if nodes[u]["type"] in TASKS else 0
        if not outs and not extra:
            memo[u] = (1, steps_here)
            return memo[u]
        total, best = 0, 0
        for f in outs:
            c, l = walk(f["to"])
            total += c
            best = max(best, l)
        if nodes[u]["type"] == "parallelGateway" and len(outs) > 1:
            # branches run together and meet again: count the paths of one branch
            total = max(walk(f["to"])[0] for f in outs)
        for b in extra:
            c, l = walk(b)
            total += c
            best = max(best, l)
        memo[u] = (total, best + steps_here)
        return memo[u]
    for s in starts:
        c, l = walk(s)
        count_paths += c
        longest = max(longest, l)

    tasks = [n for n in flow_nodes if n["type"] in TASKS]
    metrics = dict(
        m_steps=len(tasks),
        m_human=sum(1 for n in tasks if n["type"] in ("userTask", "manualTask")),
        m_system=sum(1 for n in tasks if n["type"] in ("serviceTask", "businessRuleTask", "scriptTask")),
        m_notify=sum(1 for n in tasks if n["type"] == "sendTask"),
        m_decisions=sum(1 for n in flow_nodes if n["type"] in ("exclusiveGateway", "inclusiveGateway", "eventBasedGateway") and len(succ[n["id"]]) > 1),
        m_handoffs=len(handoffs),
        m_loops=len(back),
        m_waits=len(waits),
        m_ends=sum(1 for n in flow_nodes if n["type"] == "endEvent"),
        m_paths=count_paths,
        m_longest=longest,
    )

    # time per case
    timed = [n for n in flow_nodes if isinstance(n.get("metrics"), dict)]
    expected = None
    rows = []
    if timed:
        expected = 0.0
        for n in timed:
            mt = n["metrics"]
            w = float(mt.get("work_hours", 0) or 0)
            wt = float(mt.get("wait_hours", 0) or 0)
            sh = float(mt.get("share", 100) or 0)
            expected += (w + wt) * sh / 100.0
            rows.append((n, w, wt, sh))
        metrics["expected_hours"] = round(expected, 2)
    return dict(metrics=metrics, handoffs=handoffs, loops=back, waits=waits, auto=auto,
                decisions=decisions, time_rows=rows, expected=expected, lane_name=lane_name, nodes=nodes, succ=succ)


def fmt_h(x, t):
    if x == 0:
        return "0"
    if x < 1:
        return f"{round(x * 60)} min"
    return f"{round(x, 1):g} {t['hours']}"


def report(m, lang="en", image=None):
    t = T.get(lang, T["en"])
    a = analyse(m)
    sheet = m.get("sheet", {})
    nodes, lane_name, succ = a["nodes"], a["lane_name"], a["succ"]
    L = []
    w = L.append
    w(f"# {t['doc']}: {m['process'].get('name', '')}")
    w("")
    if image:
        w(f"![{m['process'].get('name', '')}]({image})")
        w("")
    w(f"## {t['sheet']}")
    w("")
    w(f"| {t['field']} | {t['value']} |")
    w("|---|---|")
    ends = [n.get("name") or n["id"] for n in m["nodes"] if n["type"] == "endEvent"]
    starts = [n.get("name") or n["id"] for n in m["nodes"] if n["type"] == "startEvent"]

    def row(k, v):
        if v:
            if isinstance(v, list):
                v = "; ".join(str(x) for x in v)
            w(f"| {t[k]} | {str(v).replace('|', '/')} |")
    row("purpose", sheet.get("purpose"))
    row("trigger", sheet.get("trigger") or starts)
    row("outcomes", sheet.get("outcomes") or ends)
    row("customer", sheet.get("customer"))
    row("owner", sheet.get("owner"))
    row("roles", [l.get("name") for l in m["lanes"] if l.get("name")] + [e.get("name") for e in m["external"]])
    row("in_scope", sheet.get("in_scope"))
    row("out_scope", sheet.get("out_scope"))
    row("kpis", sheet.get("kpis"))
    row("version", sheet.get("version"))
    row("date", sheet.get("date"))
    w("")
    w(f"## {t['steps']}")
    w("")
    w(f"| {t['n']} | {t['step']} | {t['who']} | {t['kind']} | {t['nxt']} |")
    w("|---|---|---|---|---|")
    # order: BFS from starts
    order, seen = [], set()
    q = deque(n["id"] for n in m["nodes"] if n["type"] == "startEvent")
    bmap = defaultdict(list)
    for n in m["nodes"]:
        if n["type"] == "boundaryEvent":
            bmap[n["attachedTo"]].append(n["id"])
    while q:
        u = q.popleft()
        if u in seen:
            continue
        seen.add(u)
        order.append(u)
        for f in succ[u]:
            q.append(f["to"])
        for b in bmap[u]:
            q.append(b)
    order += [n["id"] for n in m["nodes"] if n["id"] not in seen and n["type"] not in DATA]
    # follow the order of the diagram: left to right, then top to bottom
    try:
        geo = layout(m)
        lane_order = {l["id"]: i for i, l in enumerate(m["lanes"])}
        bfs_pos = {u: i for i, u in enumerate(order)}
        order = sorted(order, key=lambda u: (geo["rank"].get(u, 0), lane_order.get(nodes[u]["lane"], 0), bfs_pos[u]))
    except Exception:
        pass
    num = {}
    i = 0
    for u in order:
        n = nodes[u]
        if n["type"] in TASKS or n["type"] in GATEWAYS and len(succ[u]) > 1 or n["type"] in EVENTS:
            i += 1
            num[u] = i
    for u in order:
        if u not in num:
            continue
        n = nodes[u]
        name = n.get("name") or ("-" if n["type"] in GATEWAYS else n["id"])
        if n["type"] == "boundaryEvent":
            host = nodes[n["attachedTo"]]
            name = f"{name} ({t['boundary_txt']} '{host.get('name') or host['id']}')"
        nxt = []
        for f in succ[u]:
            tgt = f["to"]
            while tgt not in num and succ[tgt]:   # skip merge gateways
                tgt = succ[tgt][0]["to"]
            label = f"{num.get(tgt, '?')}"
            if f.get("name"):
                label = f"{f['name']}: {label}"
            nxt.append(label)
        who = lane_name.get(n["lane"], "")
        w(f"| {num[u]} | {name.replace('|', '/')} | {who} | {t[KIND[n['type']]]} | {', '.join(nxt)} |")
    w("")
    w(f"## {t['analysis']}")
    w("")
    w(f"### {t['summary']}")
    w("")
    w(f"| {t['metric']} | {t['count']} |")
    w("|---|---|")
    for k in ("m_steps", "m_human", "m_system", "m_notify", "m_decisions", "m_handoffs", "m_loops", "m_waits", "m_ends", "m_paths", "m_longest"):
        w(f"| {t[k]} | {a['metrics'][k]} |")
    if a["expected"] is not None:
        w(f"| {t['t_expected']} | {fmt_h(a['expected'], t)} |")
    w("")

    w(f"### {t['handoffs']}")
    w("")
    if a["handoffs"]:
        for fl, tl, fn, tn in a["handoffs"]:
            w(f"- {fl} → {tl} ({t['from_']} '{fn}' {t['to']} '{tn}')")
    else:
        w(t["none"])
    w("")
    w(f"### {t['loops']}")
    w("")
    if a["loops"]:
        for f in a["loops"]:
            w(f"- '{nodes[f['from']].get('name') or f['from']}' {t['loop_txt']} '{nodes[f['to']].get('name') or f['to']}'" + (f" ({f['name']})" if f.get("name") else ""))
    else:
        w(t["none"])
    w("")
    w(f"### {t['waits']}")
    w("")
    if a["waits"]:
        for n, why in a["waits"]:
            if why == "boundary":
                host = nodes[n["attachedTo"]]
                w(f"- {n.get('name') or n['id']}: {t['boundary_txt']} '{host.get('name') or host['id']}'")
            else:
                w(f"- {n.get('name') or n['id']} ({t[why]})")
    else:
        w(t["none"])
    w("")
    w(f"### {t['decisions']}")
    w("")
    if a["decisions"]:
        for n in a["decisions"]:
            w(f"- {n.get('name') or n['id']}: {t['why_decision']}")
    else:
        w(t["none"])
    w("")
    w(f"### {t['auto']}")
    w("")
    if a["auto"]:
        for n, why in a["auto"]:
            w(f"- {n.get('name') or n['id']} ({lane_name.get(n['lane'], '')}): {t[why]}")
    else:
        w(t["none"])
    w("")
    w(f"### {t['time']}")
    w("")
    if a["time_rows"]:
        w(f"| {t['t_step']} | {t['t_work']} | {t['t_wait']} | {t['t_share']} |")
        w("|---|---|---|---|")
        for n, wk, wt, sh in a["time_rows"]:
            w(f"| {n.get('name') or n['id']} | {fmt_h(wk, t)} | {fmt_h(wt, t)} | {sh:g}% |")
        w("")
        w(f"**{t['t_expected']}: {fmt_h(a['expected'], t)}**")
        w("")
        w(f"_{t['t_note']}_")
        if any(n["type"] == "parallelGateway" for n in m["nodes"]):
            w("")
            w(f"_{t['t_par']}_")
    else:
        w(f"_{t['no_metrics']}_")
    w("")
    w(f"### {t['style']}")
    w("")
    rep = style_report(m)
    if rep:
        for lvl, msg in rep:
            w(f"- [{lvl.upper()}] {msg}")
    else:
        w(t["no_issues"])
    w("")
    return "\n".join(L), a


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--lang", default="en", choices=sorted(T))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--image", default=None, help="diagram image to embed at the top (path relative to the report, e.g. process.png)")
    args = ap.parse_args()
    m = load(args.model)
    errs = structural_errors(m)
    if errs:
        print("MODEL ERRORS:")
        for e in errs:
            print(f"  - {e}")
        sys.exit(2)
    text, a = report(m, args.lang, args.image)
    if args.json:
        print(json.dumps(a["metrics"], indent=2))
        return
    out = args.out or os.path.splitext(args.model)[0] + "-report.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"REPORT WRITTEN: {out}")


if __name__ == "__main__":
    main()
