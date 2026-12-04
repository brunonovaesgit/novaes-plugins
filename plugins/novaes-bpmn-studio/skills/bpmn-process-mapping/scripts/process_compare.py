#!/usr/bin/env python3
"""
process_compare.py - compare a current process (AS-IS) with a redesigned one (TO-BE)
and write a Markdown report: metrics side by side, what was removed, added and
changed, and a starting backlog where each change becomes an item with a
hypothesis and an indicator for the team to refine.

Steps are matched by id first, then by name (case and spacing ignored).

Python standard library only. No network access.

Usage:
  python3 process_compare.py as-is.json to-be.json [-o comparison.md] [--lang en|pt|es]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpmn_build import load, TASKS, GATEWAYS  # noqa: E402
from process_report import analyse, fmt_h, T as RT  # noqa: E402

T = {
    "en": dict(title="AS-IS x TO-BE", metrics="Metrics", metric="Metric", asis="AS-IS", tobe="TO-BE", delta="Change",
               removed="Removed steps", added="New steps", changed="Changed steps", none="None.",
               moved="moved from '{a}' to '{b}'", retyped="now {b} (was {a})", renamed="renamed from '{a}'",
               backlog="Starting backlog", item="Item", hyp="Hypothesis", ind="Indicator to follow",
               b_removed="Stop doing '{s}'", b_added="Introduce '{s}'", b_moved="Move '{s}' to {b}", b_retyped="Change how '{s}' is done ({b})",
               h_removed="Removing this step reduces time and effort per case without hurting the outcome.",
               h_added="This step improves the outcome, the speed or the control of the process.",
               h_moved="The role that receives it can do it faster or with fewer hand-offs.",
               h_retyped="Doing it this way reduces manual effort and errors.",
               i_time="Expected time per case", i_handoff="Hand-offs per case", i_manual="Share of cases handled by people", i_error="Rework / error rate",
               note="This backlog is a starting point generated from the differences between the diagrams. Refine each item with the team: write the user story, the acceptance criteria and the target value of the indicator."),
    "pt": dict(title="AS-IS x TO-BE", metrics="Métricas", metric="Métrica", asis="AS-IS", tobe="TO-BE", delta="Variação",
               removed="Etapas removidas", added="Etapas novas", changed="Etapas alteradas", none="Nenhuma.",
               moved="passou de '{a}' para '{b}'", retyped="agora {b} (era {a})", renamed="renomeada de '{a}'",
               backlog="Backlog inicial", item="Item", hyp="Hipótese", ind="Indicador para acompanhar",
               b_removed="Deixar de fazer '{s}'", b_added="Introduzir '{s}'", b_moved="Passar '{s}' para {b}", b_retyped="Mudar a forma de fazer '{s}' ({b})",
               h_removed="Remover esta etapa reduz tempo e esforço por caso sem prejudicar o resultado.",
               h_added="Esta etapa melhora o resultado, a velocidade ou o controle do processo.",
               h_moved="O papel que recebe a etapa consegue fazê-la mais rápido ou com menos passagens de bastão.",
               h_retyped="Fazer desta forma reduz esforço manual e erros.",
               i_time="Tempo esperado por caso", i_handoff="Passagens de bastão por caso", i_manual="% dos casos tratados por pessoas", i_error="Taxa de retrabalho / erro",
               note="Este backlog é um ponto de partida gerado a partir das diferenças entre os diagramas. Refine cada item com o time: escreva a história de usuário, os critérios de aceite e o valor-alvo do indicador."),
    "es": dict(title="AS-IS x TO-BE", metrics="Métricas", metric="Métrica", asis="AS-IS", tobe="TO-BE", delta="Variación",
               removed="Pasos eliminados", added="Pasos nuevos", changed="Pasos modificados", none="Ninguno.",
               moved="pasó de '{a}' a '{b}'", retyped="ahora {b} (era {a})", renamed="renombrado de '{a}'",
               backlog="Backlog inicial", item="Ítem", hyp="Hipótesis", ind="Indicador a seguir",
               b_removed="Dejar de hacer '{s}'", b_added="Introducir '{s}'", b_moved="Pasar '{s}' a {b}", b_retyped="Cambiar la forma de hacer '{s}' ({b})",
               h_removed="Eliminar este paso reduce tiempo y esfuerzo por caso sin afectar el resultado.",
               h_added="Este paso mejora el resultado, la velocidad o el control del proceso.",
               h_moved="El rol que lo recibe puede hacerlo más rápido o con menos traspasos.",
               h_retyped="Hacerlo de esta forma reduce esfuerzo manual y errores.",
               i_time="Tiempo esperado por caso", i_handoff="Traspasos por caso", i_manual="% de casos atendidos por personas", i_error="Tasa de retrabajo / error",
               note="Este backlog es un punto de partida generado a partir de las diferencias entre los diagramas. Refine cada ítem con el equipo: historia de usuario, criterios de aceptación y valor objetivo del indicador."),
}

KIND = {"userTask": "k_human", "serviceTask": "k_system", "sendTask": "k_send", "receiveTask": "k_receive",
        "manualTask": "k_manual", "businessRuleTask": "k_rule", "scriptTask": "k_script", "subProcess": "k_sub",
        "callActivity": "k_call", "task": "k_task"}


def norm(s):
    return " ".join((s or "").lower().split())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("asis")
    ap.add_argument("tobe")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--lang", default="en", choices=sorted(T))
    args = ap.parse_args()
    t, rt = T[args.lang], RT[args.lang]
    A, B = load(args.asis), load(args.tobe)
    aa, ab = analyse(A), analyse(B)
    lane_a = {l["id"]: l.get("name") or l["id"] for l in A["lanes"]}
    lane_b = {l["id"]: l.get("name") or l["id"] for l in B["lanes"]}
    ta = [n for n in A["nodes"] if n["type"] in TASKS]
    tb = [n for n in B["nodes"] if n["type"] in TASKS]

    match = {}
    by_id_b = {n["id"]: n for n in tb}
    by_name_b = {norm(n["name"]): n for n in tb if n.get("name")}
    used = set()
    for n in ta:
        m = by_id_b.get(n["id"])
        if m is None and n.get("name"):
            m = by_name_b.get(norm(n["name"]))
        if m is not None and m["id"] not in used:
            match[n["id"]] = m
            used.add(m["id"])
    removed = [n for n in ta if n["id"] not in match]
    added = [n for n in tb if n["id"] not in used]
    changed = []
    for n in ta:
        m = match.get(n["id"])
        if not m:
            continue
        diffs = []
        if lane_a.get(n["lane"]) != lane_b.get(m["lane"]):
            diffs.append(("moved", lane_a.get(n["lane"]), lane_b.get(m["lane"])))
        if n["type"] != m["type"]:
            diffs.append(("retyped", rt[KIND[n["type"]]], rt[KIND[m["type"]]]))
        if norm(n.get("name")) != norm(m.get("name")):
            diffs.append(("renamed", n.get("name"), m.get("name")))
        if diffs:
            changed.append((n, m, diffs))

    L = []
    w = L.append
    w(f"# {t['title']}: {B['process'].get('name') or A['process'].get('name')}")
    w("")
    w(f"## {t['metrics']}")
    w("")
    w(f"| {t['metric']} | {t['asis']} | {t['tobe']} | {t['delta']} |")
    w("|---|---|---|---|")
    for k in ("m_steps", "m_human", "m_system", "m_notify", "m_decisions", "m_handoffs", "m_loops", "m_waits", "m_paths", "m_longest"):
        x, y = aa["metrics"][k], ab["metrics"][k]
        d = y - x
        w(f"| {rt[k]} | {x} | {y} | {'+' if d > 0 else ''}{d} |")
    if aa["expected"] is not None and ab["expected"] is not None:
        x, y = aa["expected"], ab["expected"]
        pct = f" ({(y - x) / x * 100:+.0f}%)" if x else ""
        w(f"| {rt['t_expected']} | {fmt_h(x, rt)} | {fmt_h(y, rt)} | {fmt_h(round(y - x, 2), rt) if y >= x else '-' + fmt_h(round(x - y, 2), rt)}{pct} |")
    w("")
    w(f"## {t['removed']}")
    w("")
    w("\n".join(f"- {n.get('name') or n['id']} ({lane_a.get(n['lane'])})" for n in removed) or t["none"])
    w("")
    w(f"## {t['added']}")
    w("")
    w("\n".join(f"- {n.get('name') or n['id']} ({lane_b.get(n['lane'])}, {rt[KIND[n['type']]]})" for n in added) or t["none"])
    w("")
    w(f"## {t['changed']}")
    w("")
    if changed:
        for n, m, diffs in changed:
            parts = [t[k].format(a=a_, b=b_) for k, a_, b_ in diffs]
            w(f"- {m.get('name') or m['id']}: " + "; ".join(parts))
    else:
        w(t["none"])
    w("")
    w(f"## {t['backlog']}")
    w("")
    w(f"| {t['item']} | {t['hyp']} | {t['ind']} |")
    w("|---|---|---|")
    for n in removed:
        w(f"| {t['b_removed'].format(s=n.get('name') or n['id'])} | {t['h_removed']} | {t['i_time']} |")
    for n in added:
        ind = t["i_manual"] if n["type"] in ("serviceTask", "businessRuleTask", "scriptTask") else t["i_time"]
        w(f"| {t['b_added'].format(s=n.get('name') or n['id'])} | {t['h_added']} | {ind} |")
    for n, m, diffs in changed:
        for k, a_, b_ in diffs:
            if k == "moved":
                w(f"| {t['b_moved'].format(s=m.get('name') or m['id'], b=b_)} | {t['h_moved']} | {t['i_handoff']} |")
            elif k == "retyped":
                w(f"| {t['b_retyped'].format(s=m.get('name') or m['id'], b=b_)} | {t['h_retyped']} | {t['i_manual']} |")
    w("")
    w(f"_{t['note']}_")
    w("")
    out = args.out or os.path.join(os.path.dirname(args.tobe) or ".", "as-is-vs-to-be.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print(f"COMPARISON WRITTEN: {out}")


if __name__ == "__main__":
    main()
