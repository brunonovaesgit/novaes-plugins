#!/usr/bin/env python3
"""
bpmn_import.py - read an existing BPMN 2.0 file (exported from Camunda, bpmn.io,
Bizagi, Signavio, ARIS, Visio, draw.io...) and write the JSON model used by
bpmn_build.py, so the diagram can be reviewed, analysed, improved and re-drawn.

Python standard library only. No network access.

Usage:
  python3 bpmn_import.py diagram.bpmn [-o model.json]

What is kept: participants (pools), lanes, events with their markers, tasks by type,
gateways, sequence flows with names, message flows, boundary events, data objects,
data stores, text annotations and their associations.

What is simplified (and reported): expanded sub-processes become collapsed
sub-processes (their inner steps are listed in the report so nothing is lost),
pools other than the main one become external "black box" pools, and the
original layout is replaced by an automatic one.
"""
import argparse
import json
import sys
import xml.etree.ElementTree as ET

NS = "http://www.omg.org/spec/BPMN/20100524/MODEL"

TASK_TAGS = {"task", "userTask", "serviceTask", "sendTask", "receiveTask", "manualTask",
             "businessRuleTask", "scriptTask", "subProcess", "callActivity", "transaction", "adHocSubProcess"}
GW_TAGS = {"exclusiveGateway", "parallelGateway", "inclusiveGateway", "eventBasedGateway", "complexGateway"}
EV_TAGS = {"startEvent", "endEvent", "intermediateCatchEvent", "intermediateThrowEvent", "boundaryEvent"}
MARK = {"messageEventDefinition": "message", "timerEventDefinition": "timer", "errorEventDefinition": "error",
        "signalEventDefinition": "signal", "conditionalEventDefinition": "conditional",
        "escalationEventDefinition": "escalation", "terminateEventDefinition": "terminate",
        "compensateEventDefinition": "compensation"}


def local(tag):
    return tag.split("}", 1)[1] if "}" in tag else tag


def clean(s):
    return " ".join((s or "").split())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bpmn")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()

    try:
        tree = ET.parse(args.bpmn)
    except ET.ParseError as e:
        print(f"Not a readable XML file: {e}")
        sys.exit(2)
    root = tree.getroot()
    if local(root.tag) != "definitions":
        print("This does not look like a BPMN 2.0 file (no <definitions> root).")
        sys.exit(2)

    notes = []
    processes = {p.get("id"): p for p in root.iter() if local(p.tag) == "process"}
    participants = [p for p in root.iter() if local(p.tag) == "participant"]

    def size(p):
        return sum(1 for e in p.iter() if local(e.tag) in TASK_TAGS | GW_TAGS | EV_TAGS)

    if not processes:
        print("No <process> found in the file.")
        sys.exit(2)
    main_pid = max(processes, key=lambda k: size(processes[k]))
    proc = processes[main_pid]
    main_part = next((p for p in participants if p.get("processRef") == main_pid), None)

    model = {
        "process": {"id": main_pid, "name": clean(proc.get("name")) or clean(main_part.get("name") if main_part is not None else "") or "Process"},
        "pool": clean(main_part.get("name")) if main_part is not None and main_part.get("name") else clean(proc.get("name")) or "Process",
        "lanes": [], "external": [], "nodes": [], "flows": [], "messages": [],
        "annotations": [], "associations": [],
    }

    # ids of elements inside other pools -> participant id
    owner = {}
    for p in participants:
        if p is main_part:
            continue
        pid = p.get("id")
        model["external"].append({"id": pid, "name": clean(p.get("name"))})
        pref = p.get("processRef")
        if pref and pref in processes:
            inner = [e for e in processes[pref].iter() if e.get("id")]
            for e in inner:
                owner[e.get("id")] = pid
            n_inner = sum(1 for e in inner if local(e.tag) in TASK_TAGS | GW_TAGS | EV_TAGS)
            if n_inner:
                notes.append(f"Pool '{clean(p.get('name')) or pid}' had {n_inner} elements of its own; it is kept as an external (black box) pool. Model it separately if its inside matters.")
    if main_part is not None:
        owner[main_part.get("id")] = None

    # lanes (flatten child lane sets: use the innermost lanes)
    lane_of = {}
    leaf_lanes = []
    for lane in proc.iter():
        if local(lane.tag) != "lane":
            continue
        has_child = any(local(c.tag) == "childLaneSet" for c in lane)
        if has_child:
            continue
        leaf_lanes.append(lane)
    for lane in leaf_lanes:
        model["lanes"].append({"id": lane.get("id"), "name": clean(lane.get("name"))})
        for ref in lane:
            if local(ref.tag) == "flowNodeRef" and ref.text:
                lane_of[ref.text.strip()] = lane.get("id")
    if not model["lanes"]:
        model["lanes"] = [{"id": "Lane_1", "name": ""}]
    default_lane = model["lanes"][0]["id"]

    # flow elements directly under the process (sub-process content is summarised)
    for el in list(proc):
        tag = local(el.tag)
        eid = el.get("id")
        name = clean(el.get("name"))
        if tag in TASK_TAGS:
            t = tag
            if tag in ("transaction", "adHocSubProcess"):
                t = "subProcess"
            node = {"id": eid, "type": t, "name": name, "lane": lane_of.get(eid, default_lane)}
            if t == "subProcess":
                inner = [clean(c.get("name")) or c.get("id") for c in el.iter() if c is not el and local(c.tag) in TASK_TAGS]
                if inner:
                    node["documentation"] = "Inner steps: " + "; ".join(inner)
                    notes.append(f"Sub-process '{name or eid}' was collapsed. Inner steps: {', '.join(inner)}.")
            model["nodes"].append(node)
            # data associations
            for c in el:
                ct = local(c.tag)
                if ct == "dataInputAssociation":
                    src = next((x.text.strip() for x in c if local(x.tag) == "sourceRef" and x.text), None)
                    if src:
                        model["associations"].append({"from": src, "to": eid})
                if ct == "dataOutputAssociation":
                    tgt = next((x.text.strip() for x in c if local(x.tag) == "targetRef" and x.text), None)
                    if tgt:
                        model["associations"].append({"from": eid, "to": tgt})
        elif tag in GW_TAGS:
            t = "inclusiveGateway" if tag == "complexGateway" else tag
            if tag == "complexGateway":
                notes.append(f"Complex gateway '{name or eid}' was converted to an inclusive gateway.")
            model["nodes"].append({"id": eid, "type": t, "name": name, "lane": lane_of.get(eid, default_lane)})
        elif tag in EV_TAGS:
            node = {"id": eid, "type": tag, "name": name, "lane": lane_of.get(eid, default_lane)}
            for c in el:
                if local(c.tag) in MARK:
                    node["marker"] = MARK[local(c.tag)]
                    if local(c.tag) == "timerEventDefinition":
                        for tch in c:
                            if tch.text and tch.text.strip():
                                node["timer"] = tch.text.strip()
                    break
            if tag == "boundaryEvent":
                node["attachedTo"] = el.get("attachedToRef")
                node["interrupting"] = el.get("cancelActivity", "true") != "false"
                # boundary events usually are not in lane refs: use host lane
                node["lane"] = lane_of.get(el.get("attachedToRef"), node["lane"])
            if tag == "startEvent" and el.get("isInterrupting") == "false":
                node["interrupting"] = False
            model["nodes"].append(node)
        elif tag == "sequenceFlow":
            model["flows"].append({"id": eid, "from": el.get("sourceRef"), "to": el.get("targetRef"), "name": name})
        elif tag == "dataObjectReference":
            model["nodes"].append({"id": eid, "type": "dataObject", "name": name, "lane": lane_of.get(eid, default_lane)})
        elif tag == "dataStoreReference":
            model["nodes"].append({"id": eid, "type": "dataStore", "name": name, "lane": lane_of.get(eid, default_lane)})
        elif tag == "textAnnotation":
            txt = "".join(clean(c.text) for c in el if local(c.tag) == "text")
            model["annotations"].append({"id": eid, "text": txt})
        elif tag == "association":
            model["associations"].append({"id": eid, "from": el.get("sourceRef"), "to": el.get("targetRef")})

    # data store references may live under collaboration in some tools: ignore silently
    node_ids = {n["id"] for n in model["nodes"]}
    ann_ids = {a["id"] for a in model["annotations"]}
    model["associations"] = [a for a in model["associations"]
                             if (a["from"] in node_ids | ann_ids) and (a["to"] in node_ids | ann_ids)]

    # message flows
    ext_ids = {e["id"] for e in model["external"]}
    for mf in root.iter():
        if local(mf.tag) != "messageFlow":
            continue
        src, tgt = mf.get("sourceRef"), mf.get("targetRef")

        def resolve(x):
            if x in node_ids or x in ext_ids:
                return x
            if x in owner and owner[x]:
                return owner[x]
            if main_part is not None and x == main_part.get("id"):
                return None
            return None
        a, b = resolve(src), resolve(tgt)
        if a and b and not (a in ext_ids and b in ext_ids) and not (a in node_ids and b in node_ids):
            model["messages"].append({"id": mf.get("id"), "from": a, "to": b, "name": clean(mf.get("name"))})
        else:
            notes.append(f"Message flow '{clean(mf.get('name')) or mf.get('id')}' could not be mapped (it touches the pool border or another external pool) and was left out.")

    out = args.out or args.bpmn.rsplit(".", 1)[0] + ".json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False, indent=2)
    print(f"MODEL WRITTEN: {out}")
    print(f"  {len(model['nodes'])} nodes, {len(model['flows'])} sequence flows, {len(model['messages'])} message flows, "
          f"{len(model['lanes'])} lanes, {len(model['external'])} external pools")
    if notes:
        print("IMPORT NOTES")
        for n in notes:
            print(f"  - {n}")


if __name__ == "__main__":
    main()
