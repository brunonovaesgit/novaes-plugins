#!/usr/bin/env python3
"""
bpmn_build.py - turn a small JSON process model into:
  * a BPMN 2.0 XML file with diagram layout (opens in demo.bpmn.io, Camunda Modeler, etc.)
  * a black-and-white SVG drawing of the same diagram (PNG too, when a converter is available)
  * a style report (problems that make a diagram hard to read)

Python standard library only. No network access. Nothing is sent anywhere.

Usage:
  python3 bpmn_build.py model.json [--out DIR] [--name BASENAME] [--no-png]
  python3 bpmn_build.py model.json --lint-only

The JSON format is documented in references/model-format.md.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from collections import defaultdict, deque

# ----------------------------------------------------------------------------
# Element catalogue
# ----------------------------------------------------------------------------
TASKS = {"task", "userTask", "serviceTask", "sendTask", "receiveTask", "manualTask",
         "businessRuleTask", "scriptTask", "subProcess", "callActivity"}
GATEWAYS = {"exclusiveGateway", "parallelGateway", "inclusiveGateway", "eventBasedGateway"}
EVENTS = {"startEvent", "endEvent", "intermediateCatchEvent", "intermediateThrowEvent", "boundaryEvent"}
MARKERS = {"message", "timer", "error", "signal", "conditional", "escalation", "terminate", "compensation"}
DATA = {"dataObject", "dataStore"}

TASK_W, TASK_H = 140, 76
GW = 50                      # gateway bounding box
EV = 36                      # event diameter
COL_W = 185                  # horizontal distance between ranks
ROW_H = 125                  # vertical distance between rows inside a lane
LANE_PAD_TOP = 34
LANE_PAD_BOTTOM = 34
POOL_LABEL_W = 36
LANE_LABEL_W = 36
EXT_POOL_H = 64
EXT_GAP = 70
MARGIN = 30
FIRST_X = 70                 # distance from lane label to first element centre column offset
INK = "#111"
FONT = "Inter, Helvetica, Arial, sans-serif"


class ModelError(Exception):
    pass


def size_of(node):
    t = node["type"]
    if t in TASKS:
        return TASK_W, TASK_H
    if t in GATEWAYS:
        return GW, GW
    if t in EVENTS:
        return EV, EV
    if t == "dataObject":
        return 36, 50
    if t == "dataStore":
        return 50, 50
    raise ModelError(f"Unknown node type '{t}' (node '{node.get('id')}')")


def asc_id(i, asc):
    return asc.get("id", f"Association_{i+1}")


def xml_id(s):
    s = re.sub(r"[^A-Za-z0-9_.-]", "_", str(s))
    if not re.match(r"[A-Za-z_]", s):
        s = "id_" + s
    return s


# ----------------------------------------------------------------------------
# Loading and checking the model
# ----------------------------------------------------------------------------
def load(path):
    with open(path, encoding="utf-8") as f:
        return normalize(json.load(f))


def normalize(m):
    m.setdefault("process", {})
    m["process"].setdefault("id", "Process_1")
    m["process"].setdefault("name", m.get("pool", "Process"))
    m.setdefault("pool", m["process"]["name"])
    m.setdefault("lanes", [])
    m.setdefault("external", [])
    m.setdefault("nodes", [])
    m.setdefault("flows", [])
    m.setdefault("messages", [])
    m.setdefault("associations", [])
    m.setdefault("annotations", [])
    if not m["lanes"]:
        m["lanes"] = [{"id": "Lane_1", "name": ""}]
        m["_implicit_lane"] = True
    default_lane = m["lanes"][0]["id"]
    for n in m["nodes"]:
        if "id" not in n or "type" not in n:
            raise ModelError(f"Every node needs 'id' and 'type': {n}")
        n.setdefault("name", "")
        n.setdefault("lane", default_lane)
        if n["type"] == "boundaryEvent":
            n.setdefault("interrupting", True)
    for i, f in enumerate(m["flows"]):
        f.setdefault("id", f"Flow_{i+1}")
        f.setdefault("name", "")
    for i, f in enumerate(m["messages"]):
        f.setdefault("id", f"Message_{i+1}")
        f.setdefault("name", "")
    return m


def structural_errors(m):
    errs = []
    ids = [n["id"] for n in m["nodes"]] + [l["id"] for l in m["lanes"]] + [e["id"] for e in m["external"]]
    seen = set()
    for i in ids:
        if i in seen:
            errs.append(f"Duplicate id '{i}'.")
        seen.add(i)
    node_ids = {n["id"] for n in m["nodes"]}
    lane_ids = {l["id"] for l in m["lanes"]}
    ext_ids = {e["id"] for e in m["external"]}
    for n in m["nodes"]:
        if n["lane"] not in lane_ids:
            errs.append(f"Node '{n['id']}' is in unknown lane '{n['lane']}'.")
        if n["type"] in EVENTS and n.get("marker") and n["marker"] not in MARKERS:
            errs.append(f"Node '{n['id']}' has unknown marker '{n['marker']}'.")
        if n["type"] == "boundaryEvent":
            host = n.get("attachedTo")
            if host not in node_ids:
                errs.append(f"Boundary event '{n['id']}' must have 'attachedTo' pointing to a task.")
            else:
                h = next(x for x in m["nodes"] if x["id"] == host)
                if h["type"] not in TASKS:
                    errs.append(f"Boundary event '{n['id']}' is attached to '{host}', which is not a task.")
    for f in m["flows"]:
        for end in ("from", "to"):
            if f.get(end) not in node_ids:
                errs.append(f"Sequence flow '{f['id']}' {end} unknown node '{f.get(end)}'.")
        if f.get("to") in node_ids and next(x for x in m["nodes"] if x["id"] == f["to"])["type"] in ("startEvent", "boundaryEvent"):
            errs.append(f"Sequence flow '{f['id']}' goes INTO a start/boundary event; those only have outgoing flows.")
        if f.get("from") in node_ids and next(x for x in m["nodes"] if x["id"] == f["from"])["type"] == "endEvent":
            errs.append(f"Sequence flow '{f['id']}' leaves an end event; end events only have incoming flows.")
    for f in m["messages"]:
        for end in ("from", "to"):
            if f.get(end) not in node_ids | ext_ids:
                errs.append(f"Message flow '{f['id']}' {end} unknown element '{f.get(end)}'.")
        if f.get("from") in node_ids and f.get("to") in node_ids:
            errs.append(f"Message flow '{f['id']}' connects two elements of the same pool; use a sequence flow, or model the other party as an external pool.")
        if f.get("from") in ext_ids and f.get("to") in ext_ids:
            errs.append(f"Message flow '{f['id']}' connects two external pools; at least one end must be in the main pool.")
    return errs


# ----------------------------------------------------------------------------
# Style report
# ----------------------------------------------------------------------------
def style_report(m):
    """Return list of (level, message). level: 'error' | 'warning' | 'tip'."""
    out = []
    nodes = {n["id"]: n for n in m["nodes"]}
    incoming = defaultdict(list)
    outgoing = defaultdict(list)
    for f in m["flows"]:
        outgoing[f["from"]].append(f)
        incoming[f["to"]].append(f)
    flow_nodes = [n for n in m["nodes"] if n["type"] not in DATA]

    starts = [n for n in flow_nodes if n["type"] == "startEvent"]
    ends = [n for n in flow_nodes if n["type"] == "endEvent"]
    if not starts:
        out.append(("error", "The process has no start event. Every process needs to show what triggers it."))
    if not ends:
        out.append(("error", "The process has no end event. Show how (and in which states) it can finish."))
    if len(starts) > 1:
        out.append(("tip", f"There are {len(starts)} start events. That is valid, but check each one is a different trigger."))

    for n in flow_nodes:
        t, name = n["type"], n["name"].strip()
        nid = n["id"]
        label = f"'{name or nid}'"
        if t not in ("startEvent", "boundaryEvent") and not incoming[nid]:
            out.append(("error", f"{label} has no incoming flow. How does the work get here?"))
        if t != "endEvent" and not outgoing[nid]:
            out.append(("error", f"{label} has no outgoing flow. Where does the work go next? If the path ends here, add an end event."))
        if t in TASKS:
            if not name:
                out.append(("error", f"Task '{nid}' has no name."))
            elif len(name.split()) < 2:
                out.append(("warning", f"Task {label} has a one-word name. Use verb + object (e.g. 'Approve request')."))
            if len(incoming[nid]) > 1:
                out.append(("warning", f"Task {label} receives {len(incoming[nid])} flows directly. Join them with a gateway first (exclusive if only one arrives, parallel if all must arrive); tools read direct joins differently."))
            if len(outgoing[nid]) > 1:
                out.append(("warning", f"Task {label} has {len(outgoing[nid])} outgoing flows, which means they all run in parallel. If only one path should be taken, add an exclusive gateway after the task."))
        if t in ("startEvent", "endEvent") and not name:
            out.append(("warning", f"Event '{nid}' has no name. Name start events by their trigger and end events by the end state (e.g. 'Account opened')."))
        if t in GATEWAYS:
            n_out, n_in = len(outgoing[nid]), len(incoming[nid])
            if n_out <= 1 and n_in <= 1:
                out.append(("warning", f"Gateway {label} has one way in and one way out, so it does nothing. Remove it."))
            if n_out > 1 and t in ("exclusiveGateway", "inclusiveGateway"):
                if not name:
                    out.append(("warning", f"Splitting gateway '{nid}' has no question. Label it with the question it answers (e.g. 'Amount above limit?')."))
                unlabeled = [f for f in outgoing[nid] if not f["name"].strip()]
                if unlabeled:
                    out.append(("warning", f"Gateway {label}: {len(unlabeled)} outgoing flow(s) without a label. Label each path with its answer (e.g. 'Yes' / 'No')."))
                prev = [nodes[f["from"]] for f in incoming[nid]]
                if any(p["type"] in GATEWAYS for p in prev):
                    out.append(("tip", f"Gateway {label} follows another gateway. A gateway does not decide anything: make sure a task before it produces the decision."))
            if n_out > 1 and n_in > 1:
                out.append(("warning", f"Gateway {label} both merges and splits. Split it in two: a merge gateway, then the splitting one (several tools reject a gateway that does both)."))
            if n_out > 1 and t == "parallelGateway":
                if any(f["name"].strip() for f in outgoing[nid]):
                    out.append(("warning", f"Parallel gateway {label} has labelled paths. Parallel paths have no conditions: all of them run."))
        if t == "boundaryEvent" and not n.get("marker"):
            out.append(("warning", f"Boundary event '{nid}' has no marker. Say what interrupts the task: timer, message or error."))
        if t in ("intermediateCatchEvent",) and not n.get("marker"):
            out.append(("warning", f"Intermediate event '{nid}' has no marker (timer, message...)."))

    ends_ = [n for n in flow_nodes if n["type"] == "endEvent"]
    informs = any(n["type"] == "sendTask" or (n["type"] in ("endEvent", "intermediateThrowEvent") and n.get("marker") == "message")
                  for n in flow_nodes) or bool(m["messages"])
    if len(ends_) >= 2 and not informs:
        out.append(("tip", "No step tells anyone how the process ended. Check whether the requester or customer is informed of each outcome (a send task or a message end event)."))

    seen_pairs = set()
    for f in m["flows"]:
        k = (f["from"], f["to"])
        if k in seen_pairs:
            out.append(("warning", f"Two sequence flows connect '{nodes[f['from']]['name'] or f['from']}' to '{nodes[f['to']]['name'] or f['to']}'. Keep one."))
        seen_pairs.add(k)
    for n in flow_nodes:
        if n["type"] == "endEvent" and len(incoming[n["id"]]) > 1:
            out.append(("tip", f"End event '{n['name'] or n['id']}' receives several flows. Valid, but a merge gateway before it reads more clearly."))

    # lanes without work
    used = {n["lane"] for n in m["nodes"]}
    for l in m["lanes"]:
        if l["id"] not in used and len(m["lanes"]) > 1:
            out.append(("warning", f"Lane '{l['name'] or l['id']}' is empty. Remove it or place its work."))
    if len(m["lanes"]) > 1 and any(re.search(r"\b(dept|department|departamento|área|area)\b", l.get("name", ""), re.I) for l in m["lanes"]):
        out.append(("tip", "Some lanes are named after departments. Lanes read better as roles (who does the work), e.g. 'Fraud analyst'."))

    work = [n for n in flow_nodes if n["type"] in TASKS]
    if len(flow_nodes) > 30:
        out.append(("tip", f"The diagram has {len(flow_nodes)} elements. Consider collapsing parts into sub-processes so a reader can see the whole on one screen."))
    if work and all(n["type"] == "task" for n in work):
        out.append(("tip", "All tasks are generic. Marking who/what does them (userTask for people, serviceTask for systems, sendTask for notifications) makes automation candidates visible."))

    # unreachable from start
    if starts:
        reach = set()
        q = deque(s["id"] for s in starts)
        boundary_of = defaultdict(list)
        for n in flow_nodes:
            if n["type"] == "boundaryEvent":
                boundary_of[n["attachedTo"]].append(n["id"])
        while q:
            x = q.popleft()
            if x in reach:
                continue
            reach.add(x)
            for f in outgoing[x]:
                q.append(f["to"])
            for b in boundary_of[x]:
                q.append(b)
        for n in flow_nodes:
            if n["id"] not in reach:
                out.append(("error", f"'{n['name'] or n['id']}' cannot be reached from any start event."))
    return out


# ----------------------------------------------------------------------------
# Layout
# ----------------------------------------------------------------------------
def layout(m):
    nodes = {n["id"]: n for n in m["nodes"]}
    order_index = {n["id"]: i for i, n in enumerate(m["nodes"])}
    lanes = m["lanes"]
    lane_idx = {l["id"]: i for i, l in enumerate(lanes)}
    flow_nodes = [n for n in m["nodes"] if n["type"] not in DATA]

    succ = defaultdict(list)
    pred = defaultdict(list)
    for f in m["flows"]:
        succ[f["from"]].append(f["to"])
        pred[f["to"]].append(f["from"])
    boundary_of = defaultdict(list)
    for n in flow_nodes:
        if n["type"] == "boundaryEvent":
            boundary_of[n["attachedTo"]].append(n["id"])

    # --- back edges via DFS from start events (in model order)
    back = set()
    state = {}

    def dfs(u):
        state[u] = 1
        nexts = list(succ[u]) + list(boundary_of[u])
        for v in nexts:
            if v not in nodes:
                continue
            if state.get(v) == 1:
                if v in succ[u]:
                    back.add((u, v))
            elif state.get(v) is None:
                dfs(v)
        state[u] = 2

    sys.setrecursionlimit(10000)
    roots = [n["id"] for n in flow_nodes if n["type"] == "startEvent"] + [n["id"] for n in flow_nodes]
    for r in roots:
        if state.get(r) is None and nodes[r]["type"] != "boundaryEvent":
            dfs(r)

    # --- ranks (longest path on the DAG without back edges)
    rank = {}
    indeg = defaultdict(int)
    dag_succ = defaultdict(list)
    for f in m["flows"]:
        if (f["from"], f["to"]) in back:
            continue
        dag_succ[f["from"]].append(f["to"])
        indeg[f["to"]] += 1
    for n in flow_nodes:
        if n["type"] == "boundaryEvent":
            # boundary -> its targets; boundary itself ranked with its host
            pass
    q = deque(sorted([n["id"] for n in flow_nodes if indeg[n["id"]] == 0 and n["type"] != "boundaryEvent"], key=order_index.get))
    for x in q:
        rank[x] = 0
    visited = set()
    pending = dict(indeg)
    while q:
        u = q.popleft()
        if u in visited:
            continue
        visited.add(u)
        outs = list(dag_succ[u])
        for b in boundary_of[u]:
            rank[b] = rank[u]
            outs_b = dag_succ[b]
            for v in outs_b:
                rank[v] = max(rank.get(v, 0), rank[u] + 1)
                pending[v] -= 1
                if pending[v] == 0:
                    q.append(v)
        for v in outs:
            rank[v] = max(rank.get(v, 0), rank[u] + 1)
            pending[v] -= 1
            if pending[v] == 0:
                q.append(v)
    for n in flow_nodes:  # anything left (cycles not broken, islands)
        rank.setdefault(n["id"], 0)
    # explicit overrides
    for n in flow_nodes:
        if "column" in n:
            rank[n["id"]] = int(n["column"])
    for n in flow_nodes:
        if n["type"] == "boundaryEvent":
            rank[n["id"]] = rank[n["attachedTo"]]

    # --- rows inside lanes
    occupied = defaultdict(set)    # (lane, rank) -> rows used
    row = {}
    btargets = {t for n in flow_nodes if n["type"] == "boundaryEvent" for t in succ[n["id"]]}
    # spine = happy path: from each start, always follow the FIRST outgoing flow listed in the model
    spine = []
    for st in [n["id"] for n in flow_nodes if n["type"] == "startEvent"][:1]:
        u, guard = st, 0
        while u and u not in spine and guard < 500:
            spine.append(u)
            nx = [v for v in succ[u] if (u, v) not in back]
            u = nx[0] if nx else None
            guard += 1
    spine_set = set(spine)
    spine_range = {}
    for u in spine:
        ln = nodes[u]["lane"]
        lo, hi = spine_range.get(ln, (rank[u], rank[u]))
        spine_range[ln] = (min(lo, rank[u]), max(hi, rank[u]))
    topo = [nodes[u] for u in spine] + sorted(
        [n for n in flow_nodes if n["type"] != "boundaryEvent" and n["id"] not in spine_set],
        key=lambda n: (n["id"] in btargets, rank[n["id"]], order_index[n["id"]]))
    for n in topo:
        nid, lane = n["id"], n["lane"]
        if "row" in n:
            r = int(n["row"])
        else:
            prefs = []
            for p in pred[nid]:
                if nodes[p]["type"] == "boundaryEvent" and nodes[nodes[p]["attachedTo"]]["lane"] == lane and nodes[p]["attachedTo"] in row:
                    prefs.append(row[nodes[p]["attachedTo"]] + 1)
            for p in pred[nid]:
                if p in row and nodes[p]["lane"] == lane and (p, nid) not in back:
                    prefs.append(row[p] if nodes[p]["type"] != "boundaryEvent" else row[p])
            r = None
            reserved = set()
            if nid not in spine_set and lane in spine_range and spine_range[lane][0] <= rank[nid] <= spine_range[lane][1]:
                reserved.add(0)
            prefs = [pr for pr in prefs if pr not in reserved]
            for pr in prefs:
                if pr not in occupied[(lane, rank[nid])]:
                    r = pr
                    break
            if r is None:
                r = 0
                while r in occupied[(lane, rank[nid])] or r in reserved:
                    r += 1
        occupied[(lane, rank[nid])].add(r)
        row[nid] = r
    for n in flow_nodes:
        if n["type"] == "boundaryEvent":
            row[n["id"]] = row[n["attachedTo"]]
            # targets of boundary events should sit below their host when in same lane
    # targets of boundary events in the same lane: push to a lower row if on host row
    for n in flow_nodes:
        if n["type"] == "boundaryEvent":
            host = nodes[n["attachedTo"]]
            for t in succ[n["id"]]:
                tn = nodes[t]
                if tn["lane"] == host["lane"] and row[t] == row[host["id"]] and "row" not in tn:
                    occupied[(tn["lane"], rank[t])].discard(row[t])
                    r = row[host["id"]] + 1
                    while r in occupied[(tn["lane"], rank[t])]:
                        r += 1
                    occupied[(tn["lane"], rank[t])].add(r)
                    row[t] = r

    rows_in_lane = defaultdict(int)
    for n in flow_nodes:
        rows_in_lane[n["lane"]] = max(rows_in_lane[n["lane"]], row[n["id"]] + 1)
    # data objects: placed under their associated node later
    # lane geometry
    has_back_in_lane = defaultdict(int)
    for (u, v) in back:
        has_back_in_lane[nodes[u]["lane"]] += 1
    max_rank = max([rank[n["id"]] for n in flow_nodes] + [0])

    pool_x = MARGIN
    top_ext = [e for i, e in enumerate(m["external"]) if e.get("position", "top" if i % 2 == 0 else "bottom") == "top"]
    bottom_ext = [e for e in m["external"] if e not in top_ext]
    pool_y = MARGIN + len(top_ext) * (EXT_POOL_H + EXT_GAP)
    content_x0 = pool_x + POOL_LABEL_W + LANE_LABEL_W + FIRST_X
    pool_w = POOL_LABEL_W + LANE_LABEL_W + FIRST_X + max_rank * COL_W + TASK_W / 2 + 90

    note_lanes = set()
    for an in m["annotations"]:
        if "x" in an:
            continue
        for a in m["associations"]:
            other = a["to"] if a.get("from") == an["id"] else a["from"] if a.get("to") == an["id"] else None
            if other in nodes:
                note_lanes.add(nodes[other]["lane"])
    lane_geo = {}
    y = pool_y
    lane_top_extra = {}
    for l in lanes:
        n_rows = max(rows_in_lane[l["id"]], 1)
        extra = 26 if has_back_in_lane[l["id"]] else 0
        lane_top_extra[l["id"]] = 58 if l["id"] in note_lanes else 0
        extra += lane_top_extra[l["id"]]
        h = LANE_PAD_TOP + n_rows * ROW_H + LANE_PAD_BOTTOM - 40 + extra
        h = max(h, 150)
        lane_geo[l["id"]] = (y, h)
        y += h
    pool_h = y - pool_y

    pos = {}   # id -> (cx, cy, w, h)
    for n in flow_nodes:
        if n["type"] == "boundaryEvent":
            continue
        ly, lh = lane_geo[n["lane"]]
        cx = content_x0 + rank[n["id"]] * COL_W
        cy = ly + lane_top_extra[n["lane"]] + LANE_PAD_TOP + row[n["id"]] * ROW_H + (ROW_H - 40) / 2 + 2
        w, h = size_of(n)
        pos[n["id"]] = (cx, cy, w, h)
    # boundary events on the bottom edge of their host, spread from the right
    for host, bs in boundary_of.items():
        hx, hy, hw, hh = pos[host]
        for i, b in enumerate(bs):
            bx = hx + hw / 2 - 26 - i * 44
            by = hy + hh / 2
            pos[b] = (bx, by, EV, EV)
    # data objects / stores: below or above associated node
    data_nodes = [n for n in m["nodes"] if n["type"] in DATA]
    for i, d in enumerate(data_nodes):
        anchor = None
        for a in m["associations"]:
            if a.get("from") == d["id"] and a.get("to") in pos:
                anchor = a["to"]
            if a.get("to") == d["id"] and a.get("from") in pos:
                anchor = a["from"]
        w, h = size_of(d)
        if anchor:
            ax, ay, aw, ah = pos[anchor]
            ly, lh = lane_geo[nodes[anchor]["lane"]]
            cx = ax + aw / 2 + 30
            cy = ly + lh - h / 2 - 40
        else:
            ly, lh = lane_geo[d["lane"]]
            cx, cy = content_x0 + i * 60, ly + lh - h / 2 - 40
        pos[d["id"]] = (cx, cy, w, h)

    # trim the pool to the right-most element (labels included)
    right = max(cx + max(w / 2, 60) for (cx, cy, w, h) in pos.values())
    pool_w = right - pool_x + 50

    ann_geo = {}
    for i, an in enumerate(m["annotations"]):
        anchor = None
        for a in m["associations"]:
            if a.get("from") == an["id"] and a.get("to") in pos:
                anchor = a["to"]
            if a.get("to") == an["id"] and a.get("from") in pos:
                anchor = a["from"]
        w, h = 170, 46
        if "x" in an and "y" in an:
            ann_geo[an["id"]] = (an["x"], an["y"], w, h)
        elif anchor:
            ax, ay, aw, ah = pos[anchor]
            ly, lh = lane_geo[nodes[anchor]["lane"]]
            spots = [(ax - aw / 2, ly + 6), (ax - aw / 2, ly + lh - h - 6),
                     (ax + aw / 2 + 12, ly + lh - h - 6), (ax - aw / 2 - w - 12, ly + 6),
                     (ax + aw / 2 + 12, ly + 6)]
            chosen = spots[-1]
            for (sx_, sy_) in spots:
                box = (sx_ - 4, sy_ - 4, sx_ + w + 4, sy_ + h + 4)
                clash = any(not (box[2] < cx_ - w_ / 2 - 30 or box[0] > cx_ + w_ / 2 + 30 or box[3] < cy_ - h_ / 2 - 26 or box[1] > cy_ + h_ / 2 + 26)
                            for k_, (cx_, cy_, w_, h_) in pos.items() if not k_.startswith("__ann__"))
                if not clash and sx_ > content_x0 - 60:
                    chosen = (sx_, sy_)
                    break
            ann_geo[an["id"]] = (chosen[0], chosen[1], w, h)
        else:
            ann_geo[an["id"]] = (content_x0 + i * 190, pool_y + 6, w, h)
    for k, (ax, ay, aw, ah) in ann_geo.items():
        pos.setdefault("__ann__" + k, (ax + aw / 2, ay + ah / 2, aw, ah))

    ext_geo = {}
    for i, e in enumerate(top_ext):
        ext_geo[e["id"]] = (pool_x, MARGIN + i * (EXT_POOL_H + EXT_GAP), pool_w, EXT_POOL_H)
    for i, e in enumerate(bottom_ext):
        ext_geo[e["id"]] = (pool_x, pool_y + pool_h + EXT_GAP + i * (EXT_POOL_H + EXT_GAP), pool_w, EXT_POOL_H)

    total_w = pool_x + pool_w + MARGIN
    total_h = (pool_y + pool_h + MARGIN + len(bottom_ext) * (EXT_POOL_H + EXT_GAP)) + 10

    geo = dict(ann=ann_geo, pos=pos, lanes=lane_geo, pool=(pool_x, pool_y, pool_w, pool_h), ext=ext_geo,
               back=back, w=total_w, h=total_h, nodes=nodes, rank=rank)
    geo["edges"] = route_edges(m, geo)
    geo["msg_edges"] = route_messages(m, geo)
    # move notes off any line or box
    segs = [seg for pts in geo["edges"].values() for seg in zip(pts, pts[1:])]
    segs += [seg for pts in geo["msg_edges"].values() for seg in zip(pts, pts[1:])]
    for an in m["annotations"]:
        if "x" in an:
            continue
        x0, y0, w, h = ann_geo[an["id"]]

        def free(x, y):
            box = (x - 4, y - 4, x + w + 4, y + h + 4)
            if any(_seg_hits(a, b, box) or (box[0] <= a[0] <= box[2] and box[1] <= a[1] <= box[3]) for a, b in segs):
                return False
            for k_, (cx_, cy_, w_, h_) in pos.items():
                if k_.startswith("__ann__"):
                    continue
                if not (box[2] < cx_ - w_ / 2 - 8 or box[0] > cx_ + w_ / 2 + 8 or box[3] < cy_ - h_ / 2 - 8 or box[1] > cy_ + h_ / 2 + 8):
                    return False
            return x > content_x0 - 60 and x + w < pool_x + pool_w - 10
        if not free(x0, y0):
            for dx in [20, -20, 40, -40, 60, -60, 90, -90, 120, -120, 160, -160, 200, -200, 260, -260, 320, -320]:
                if free(x0 + dx, y0):
                    ann_geo[an["id"]] = (x0 + dx, y0, w, h)
                    pos["__ann__" + an["id"]] = (x0 + dx + w / 2, y0 + h / 2, w, h)
                    break
    geo["assoc_edges"] = route_assoc(m, geo)
    return geo


def ports(n, p):
    cx, cy, w, h = p
    return dict(l=(cx - w / 2, cy), r=(cx + w / 2, cy), t=(cx, cy - h / 2), b=(cx, cy + h / 2), c=(cx, cy))


def _boxes(geo, exclude):
    out = []
    for k, (cx, cy, w, h) in geo["pos"].items():
        if k in exclude or k.startswith("__ann__"):
            continue
        n = geo["nodes"].get(k)
        if n and n["type"] == "boundaryEvent":
            pad = 2
        else:
            pad = 6
        out.append((cx - w / 2 - pad, cy - h / 2 - pad, cx + w / 2 + pad, cy + h / 2 + pad))
    return out


def _seg_hits(p1, p2, box):
    (x1, y1), (x2, y2) = p1, p2
    bx1, by1, bx2, by2 = box
    if abs(x1 - x2) < 0.5:   # vertical
        lo, hi = sorted((y1, y2))
        return bx1 < x1 < bx2 and lo < by2 and hi > by1
    if abs(y1 - y2) < 0.5:   # horizontal
        lo, hi = sorted((x1, x2))
        return by1 < y1 < by2 and lo < bx2 and hi > bx1
    return False


def _hits(pts, boxes):
    n = 0
    for a, b in zip(pts, pts[1:]):
        for bx in boxes:
            if _seg_hits(a, b, bx):
                n += 1
    return n


def _overlaps(pts, used):
    """count collinear overlaps with already routed segments"""
    n = 0
    for a, b in zip(pts, pts[1:]):
        for c, d in used:
            if abs(a[0] - b[0]) < 0.5 and abs(c[0] - d[0]) < 0.5 and abs(a[0] - c[0]) < 9:
                lo1, hi1 = sorted((a[1], b[1])); lo2, hi2 = sorted((c[1], d[1]))
                if min(hi1, hi2) - max(lo1, lo2) > 4:
                    n += 1
            if abs(a[1] - b[1]) < 0.5 and abs(c[1] - d[1]) < 0.5 and abs(a[1] - c[1]) < 9:
                lo1, hi1 = sorted((a[0], b[0])); lo2, hi2 = sorted((c[0], d[0]))
                if min(hi1, hi2) - max(lo1, lo2) > 4:
                    n += 1
    return n


def route_edges(m, geo):
    pos, nodes, back = geo["pos"], geo["nodes"], geo["back"]
    n_in = defaultdict(int)
    for f in m["flows"]:
        n_in[f["to"]] += 1
    edges = {}
    cand_map = {}
    for f in m["flows"]:
        s, t = nodes[f["from"]], nodes[f["to"]]
        ps, pt = ports(s, pos[s["id"]]), ports(t, pos[t["id"]])
        sx, sy = pos[s["id"]][:2]
        tx, ty = pos[t["id"]][:2]
        boxes = _boxes(geo, {s["id"], t["id"]} | ({s["attachedTo"]} if s["type"] == "boundaryEvent" else set()))
        cands = []
        if (s["id"], t["id"]) in back:
            ly, lh = geo["lanes"][s["lane"]]
            low = max(pos[s["id"]][1] + pos[s["id"]][3] / 2, pos[t["id"]][1] + pos[t["id"]][3] / 2) + 26
            if t["lane"] == s["lane"]:
                low = min(low, ly + lh - 12)
            cands.append([ps["b"], (sx, low), (tx, low), pt["b"]])
            high = min(pos[s["id"]][1] - pos[s["id"]][3] / 2, pos[t["id"]][1] - pos[t["id"]][3] / 2) - 26
            cands.append([ps["t"], (sx, high), (tx, high), pt["t"]])
        elif s["type"] == "boundaryEvent":
            if abs(ty - sy) < 1:
                cands.append([ps["r"], pt["l"]])
            if ty > sy:
                cands.append([ps["b"], (sx, ty), pt["l"] if tx > sx else pt["r"]])
                cands.append([ps["b"], (sx, pt["t"][1] - 20), (tx, pt["t"][1] - 20), pt["t"]])
            else:
                cands.append([ps["b"], (sx, sy + 24), (pt["l"][0] - 22, sy + 24), (pt["l"][0] - 22, ty), pt["l"]])
        elif abs(ty - sy) < 1:
            cands.append([ps["r"], pt["l"]])
            yb = max(pos[s["id"]][1] + pos[s["id"]][3] / 2, pos[t["id"]][1] + pos[t["id"]][3] / 2) + 22
            yt = min(pos[s["id"]][1] - pos[s["id"]][3] / 2, pos[t["id"]][1] - pos[t["id"]][3] / 2) - 22
            cands.append([ps["b"], (sx, yb), (tx, yb), pt["b"]])
            cands.append([ps["t"], (sx, yt), (tx, yt), pt["t"]])
        else:
            down = ty > sy
            merge_target = t["type"] in GATEWAYS and n_in[t["id"]] > 1
            if merge_target:   # horizontal, then into the gateway's top/bottom
                cands.append([ps["r"], (tx, sy), pt["t"] if down else pt["b"]])
                port = pt["t"] if down else pt["b"]
                ny = port[1] - 20 if down else port[1] + 20
                for off in (26, 46, 66):
                    xc = pt["l"][0] - off
                    if xc > ps["r"][0] + 8:
                        cands.append([ps["r"], (xc, sy), (xc, ny), (tx, ny), port])
            if s["type"] in GATEWAYS:
                cands.append([ps["b"] if down else ps["t"], (sx, ty), pt["l"]])
                if merge_target:
                    mid = (sy + ty) / 2
                    cands.append([ps["b"] if down else ps["t"], (sx, mid), (tx, mid), pt["t"] if down else pt["b"]])
            if t["type"] in GATEWAYS and not merge_target:
                cands.append([ps["r"], (tx, sy), pt["t"] if down else pt["b"]])
            for off in (26, 46, 66):
                midx = pt["l"][0] - off
                if midx > ps["r"][0] + 8:
                    cands.append([ps["r"], (midx, sy), (midx, ty), pt["l"]])
            midx = (ps["r"][0] + pt["l"][0]) / 2
            cands.append([ps["r"], (midx, sy), (midx, ty), pt["l"]])
            # short jog into the corridor next to the source, then across, then down/up
            cy_ = sy + pos[s["id"]][3] / 2 + 22 if down else sy - pos[s["id"]][3] / 2 - 22
            for off in (26, 46):
                cands.append([ps["b"] if down else ps["t"], (sx, cy_), (pt["l"][0] - off, cy_), (pt["l"][0] - off, ty), pt["l"]])
            if s["type"] in GATEWAYS:
                # leave through the opposite vertical port and come round
                opp = ps["t"] if down else ps["b"]
                oy = sy - pos[s["id"]][3] / 2 - 22 if down else sy + pos[s["id"]][3] / 2 + 22
                for off in (26, 46):
                    cands.append([opp, (sx, oy), (pt["l"][0] - off, oy), (pt["l"][0] - off, ty), pt["l"]])
                # leave vertically, travel in the gap between rows, then enter from the left
                gap = (ty - pos[t["id"]][3] / 2 - 18) if down else (ty + pos[t["id"]][3] / 2 + 18)
                cands.append([ps["b"] if down else ps["t"], (sx, gap), (pt["l"][0] - 26, gap), (pt["l"][0] - 26, ty), pt["l"]])
        cand_map[f["id"]] = (s, t, cands, boxes)

    def choose(fid, others):
        s, t, cands, boxes = cand_map[fid]
        used, used_ports = [], defaultdict(set)
        for oid, pts in others.items():
            if oid == fid:
                continue
            used.extend(zip(pts, pts[1:]))
            of = flow_by_id[oid]
            used_ports[of["from"]].add((round(pts[0][0]), round(pts[0][1])))
            used_ports[of["to"]].add((round(pts[-1][0]), round(pts[-1][1])))

        def port_conflict(c):
            k = 0
            if (round(c[0][0]), round(c[0][1])) in used_ports[s["id"]]:
                k += 1
            if t["type"] not in GATEWAYS and (round(c[-1][0]), round(c[-1][1])) in used_ports[t["id"]]:
                k += 1
            return k
        return min(cands, key=lambda c: (_hits(c, boxes), port_conflict(c), _overlaps(c, used), cands.index(c)))

    flow_by_id = {f["id"]: f for f in m["flows"]}
    def straight(f):
        a, b = pos[f["from"]], pos[f["to"]]
        return abs(a[1] - b[1]) < 1 and b[0] > a[0] and (f["from"], f["to"]) not in back
    first = sorted(m["flows"], key=lambda f: (not straight(f),))
    for f in first:                           # first pass: straight connections first
        edges[f["id"]] = choose(f["id"], edges)
    for _ in range(2):                        # improvement passes: everyone sees everyone
        for f in m["flows"]:
            edges[f["id"]] = choose(f["id"], edges)
    return edges


def route_messages(m, geo):
    pos, ext = geo["pos"], geo["ext"]
    out = {}
    used_x = []
    for f in m["messages"]:
        a, b = f["from"], f["to"]
        node_id = a if a in pos else b
        ext_id = b if node_id == a else a
        cx, cy, w, h = pos[node_id]
        ex, ey, ew, eh = ext[ext_id]
        above = ey < cy
        node_y = cy - h / 2 if above else cy + h / 2
        ext_y = ey + eh if above else ey
        boxes = _boxes(geo, {node_id})
        best = None
        for off in [0, 22, -22, 44, -44, 66, -66, 88, -88, 110, -110]:
            x = cx + off
            if any(abs(x - ux) < 10 for ux in used_x):
                continue
            if off == 0:
                pts = [(x, node_y), (x, ext_y)]
            else:
                jog = node_y - 16 if above else node_y + 16
                pts = [(cx, node_y), (cx, jog), (x, jog), (x, ext_y)]
            if _hits(pts, boxes) == 0:
                best = pts
                used_x.append(x)
                break
        if best is None:
            best = [(cx, node_y), (cx, ext_y)]
        if a == node_id:
            out[f["id"]] = best
        else:
            out[f["id"]] = list(reversed(best))
    return out


def route_assoc(m, geo):
    pos, ann = geo["pos"], geo["ann"]

    def box(k):
        if k in ann:
            x, y, w, h = ann[k]
            return (x + w / 2, y + h / 2, w, h, True)
        if k in pos:
            cx, cy, w, h = pos[k]
            return (cx, cy, w, h, False)
        return None

    def edge_point(b, toward):
        cx, cy, w, h, is_ann = b
        tx, ty = toward
        dx, dy = tx - cx, ty - cy
        if dx == 0 and dy == 0:
            return (cx, cy)
        sx = (w / 2) / abs(dx) if dx else 1e9
        sy = (h / 2) / abs(dy) if dy else 1e9
        k = min(sx, sy)
        return (cx + dx * k, cy + dy * k)

    out = {}
    for i, a in enumerate(m["associations"]):
        b1, b2 = box(a.get("from")), box(a.get("to"))
        if b1 and b2:
            p1 = edge_point(b1, (b2[0], b2[1]))
            p2 = edge_point(b2, (b1[0], b1[1]))
            out[asc_id(i, a)] = [p1, p2]
    return out


# ----------------------------------------------------------------------------
# BPMN XML
# ----------------------------------------------------------------------------
def esc(s):
    return html.escape(str(s), quote=True)


def bpmn_xml(m, geo):
    pos, nodes = geo["pos"], geo["nodes"]
    pid = xml_id(m["process"]["id"])
    collab = "Collaboration_1"
    part_main = "Participant_Main"
    incoming, outgoing = defaultdict(list), defaultdict(list)
    for f in m["flows"]:
        outgoing[f["from"]].append(xml_id(f["id"]))
        incoming[f["to"]].append(xml_id(f["id"]))

    data_ids = {n["id"] for n in m["nodes"] if n["type"] in DATA}
    ann_ids = {an["id"] for an in m["annotations"]}
    L = []
    a = L.append
    a('<?xml version="1.0" encoding="UTF-8"?>')
    a('<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
      'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
      'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
      'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" '
      'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
      'id="Definitions_1" targetNamespace="http://bpmn.io/schema/bpmn" '
      'exporter="novaes-bpmn" exporterVersion="1.0.3">')
    # messages need message refs? Not required. Collaboration:
    a(f'  <bpmn:collaboration id="{collab}">')
    a(f'    <bpmn:participant id="{part_main}" name="{esc(m["pool"])}" processRef="{pid}" />')
    for e in m["external"]:
        a(f'    <bpmn:participant id="{xml_id(e["id"])}" name="{esc(e.get("name", ""))}" />')
    for f in m["messages"]:
        a(f'    <bpmn:messageFlow id="{xml_id(f["id"])}" name="{esc(f["name"])}" sourceRef="{xml_id(f["from"])}" targetRef="{xml_id(f["to"])}" />')
    a('  </bpmn:collaboration>')

    a(f'  <bpmn:process id="{pid}" name="{esc(m["process"]["name"])}" isExecutable="false">')
    lanes_xml = [] if m.get("_implicit_lane") else m["lanes"]
    if lanes_xml:
        a('    <bpmn:laneSet id="LaneSet_1">')
    for l in lanes_xml:
        a(f'      <bpmn:lane id="{xml_id(l["id"])}" name="{esc(l.get("name", ""))}">')
        for n in m["nodes"]:
            if n["lane"] == l["id"] and n["type"] not in DATA:
                a(f'        <bpmn:flowNodeRef>{xml_id(n["id"])}</bpmn:flowNodeRef>')
        a('      </bpmn:lane>')
    if lanes_xml:
        a('    </bpmn:laneSet>')
    for n in m["nodes"]:
        t, nid = n["type"], xml_id(n["id"])
        attrs = f'id="{nid}" name="{esc(n["name"])}"'
        if t == "boundaryEvent":
            attrs += f' attachedToRef="{xml_id(n["attachedTo"])}"'
            if not n.get("interrupting", True):
                attrs += ' cancelActivity="false"'
        if t == "startEvent" and n.get("interrupting") is False:
            attrs += ' isInterrupting="false"'
        if t == "dataObject":
            a(f'    <bpmn:dataObjectReference {attrs} dataObjectRef="{nid}_do" />')
            a(f'    <bpmn:dataObject id="{nid}_do" />')
            continue
        if t == "dataStore":
            a(f'    <bpmn:dataStoreReference {attrs} />')
            continue
        tag = t
        a(f'    <bpmn:{tag} {attrs}>')
        if t == "subProcess":
            doc = n.get("documentation") or "Collapsed sub-process: detail it in its own diagram."
            a(f'      <bpmn:documentation>{esc(doc)}</bpmn:documentation>')
        for fi in incoming[n["id"]]:
            a(f'      <bpmn:incoming>{fi}</bpmn:incoming>')
        for fo in outgoing[n["id"]]:
            a(f'      <bpmn:outgoing>{fo}</bpmn:outgoing>')
        if t in TASKS:
            for i, asc in enumerate(m["associations"]):
                aid = xml_id(asc_id(i, asc))
                if asc["to"] == n["id"] and asc["from"] in data_ids:
                    a(f'      <bpmn:property id="{aid}_prop" name="__targetRef_placeholder" />')
                    a(f'      <bpmn:dataInputAssociation id="{aid}"><bpmn:sourceRef>{xml_id(asc["from"])}</bpmn:sourceRef><bpmn:targetRef>{aid}_prop</bpmn:targetRef></bpmn:dataInputAssociation>')
                if asc["from"] == n["id"] and asc["to"] in data_ids:
                    a(f'      <bpmn:dataOutputAssociation id="{aid}"><bpmn:targetRef>{xml_id(asc["to"])}</bpmn:targetRef></bpmn:dataOutputAssociation>')
        mk = n.get("marker")
        if t in EVENTS and mk:
            defn = {"message": "messageEventDefinition", "timer": "timerEventDefinition",
                    "error": "errorEventDefinition", "signal": "signalEventDefinition",
                    "conditional": "conditionalEventDefinition", "escalation": "escalationEventDefinition",
                    "terminate": "terminateEventDefinition", "compensation": "compensateEventDefinition"}[mk]
            if mk == "timer" and n.get("timer"):
                a(f'      <bpmn:{defn} id="{nid}_def"><bpmn:timeDuration xsi:type="bpmn:tFormalExpression">{esc(n["timer"])}</bpmn:timeDuration></bpmn:{defn}>')
            elif mk == "conditional":
                a(f'      <bpmn:{defn} id="{nid}_def"><bpmn:condition xsi:type="bpmn:tFormalExpression" /></bpmn:{defn}>')
            else:
                a(f'      <bpmn:{defn} id="{nid}_def" />')
        if t == "subProcess":
            a(f'      <bpmn:startEvent id="{nid}_start" name="Start"><bpmn:outgoing>{nid}_flow</bpmn:outgoing></bpmn:startEvent>')
            a(f'      <bpmn:endEvent id="{nid}_end" name="End"><bpmn:incoming>{nid}_flow</bpmn:incoming></bpmn:endEvent>')
            a(f'      <bpmn:sequenceFlow id="{nid}_flow" sourceRef="{nid}_start" targetRef="{nid}_end" />')
        a(f'    </bpmn:{tag}>')
    for f in m["flows"]:
        a(f'    <bpmn:sequenceFlow id="{xml_id(f["id"])}" name="{esc(f["name"])}" sourceRef="{xml_id(f["from"])}" targetRef="{xml_id(f["to"])}" />')
    for an in m["annotations"]:
        a(f'    <bpmn:textAnnotation id="{xml_id(an["id"])}"><bpmn:text>{esc(an["text"])}</bpmn:text></bpmn:textAnnotation>')
    for i, asc in enumerate(m["associations"]):
        src, tgt = asc["from"], asc["to"]
        if src in ann_ids or tgt in ann_ids:
            a(f'    <bpmn:association id="{xml_id(asc_id(i, asc))}" sourceRef="{xml_id(src)}" targetRef="{xml_id(tgt)}" />')
    a('  </bpmn:process>')

    # DI
    a('  <bpmndi:BPMNDiagram id="BPMNDiagram_1">')
    a(f'    <bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="{collab}">')

    def bounds(x, y, w, h):
        return f'<dc:Bounds x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" />'

    px, py, pw, ph = geo["pool"]
    a(f'      <bpmndi:BPMNShape id="{part_main}_di" bpmnElement="{part_main}" isHorizontal="true">{bounds(px, py, pw, ph)}</bpmndi:BPMNShape>')
    for l in lanes_xml:
        ly, lh = geo["lanes"][l["id"]]
        a(f'      <bpmndi:BPMNShape id="{xml_id(l["id"])}_di" bpmnElement="{xml_id(l["id"])}" isHorizontal="true">{bounds(px + POOL_LABEL_W, ly, pw - POOL_LABEL_W, lh)}</bpmndi:BPMNShape>')
    for e in m["external"]:
        x, y, w, h = geo["ext"][e["id"]]
        a(f'      <bpmndi:BPMNShape id="{xml_id(e["id"])}_di" bpmnElement="{xml_id(e["id"])}" isHorizontal="true">{bounds(x, y, w, h)}</bpmndi:BPMNShape>')
    for n in m["nodes"]:
        if n["id"] not in pos:
            continue
        cx, cy, w, h = pos[n["id"]]
        extra = ' isMarkerVisible="true"' if n["type"] == "exclusiveGateway" else (' isExpanded="false"' if n["type"] == "subProcess" else "")
        label = ""
        if n["type"] in EVENTS | GATEWAYS and n["name"]:
            lx, ly2 = (cx - 55, cy + h / 2 + 6) if not (n["type"] in GATEWAYS) else (cx - 55, cy - h / 2 - 40)
            label = f'<bpmndi:BPMNLabel>{bounds(lx, ly2, 110, 34)}</bpmndi:BPMNLabel>'
        a(f'      <bpmndi:BPMNShape id="{xml_id(n["id"])}_di" bpmnElement="{xml_id(n["id"])}"{extra}>{bounds(cx - w / 2, cy - h / 2, w, h)}{label}</bpmndi:BPMNShape>')
    for an in m["annotations"]:
        x, y, w, h = geo["ann"][an["id"]]
        a(f'      <bpmndi:BPMNShape id="{xml_id(an["id"])}_di" bpmnElement="{xml_id(an["id"])}">{bounds(x, y, w, h)}</bpmndi:BPMNShape>')

    def wps(pts):
        return "".join(f'<di:waypoint x="{x:.0f}" y="{y:.0f}" />' for x, y in pts)

    for f in m["flows"]:
        pts = geo["edges"][f["id"]]
        lab = ""
        if f["name"]:
            (x1, y1), (x2, y2) = pts[0], pts[1]
            if abs(x1 - x2) < 1:
                lx, ly = x1 + 6, (y1 + 6 if y2 > y1 else y1 - 24)
            else:
                lx, ly = x1 + 8, y1 - 22
            lab = f'<bpmndi:BPMNLabel>{bounds(lx, ly, max(40, 7 * len(f["name"])), 18)}</bpmndi:BPMNLabel>'
        a(f'      <bpmndi:BPMNEdge id="{xml_id(f["id"])}_di" bpmnElement="{xml_id(f["id"])}">{wps(pts)}{lab}</bpmndi:BPMNEdge>')
    for f in m["messages"]:
        a(f'      <bpmndi:BPMNEdge id="{xml_id(f["id"])}_di" bpmnElement="{xml_id(f["id"])}">{wps(geo["msg_edges"][f["id"]])}</bpmndi:BPMNEdge>')
    for i, asc in enumerate(m["associations"]):
        k = asc_id(i, asc)
        if k in geo["assoc_edges"]:
            a(f'      <bpmndi:BPMNEdge id="{xml_id(k)}_di" bpmnElement="{xml_id(k)}">{wps(geo["assoc_edges"][k])}</bpmndi:BPMNEdge>')
    a('    </bpmndi:BPMNPlane>')
    a('  </bpmndi:BPMNDiagram>')
    # one drill-down page per collapsed sub-process (how bpmn.io and Camunda show them)
    for n in m["nodes"]:
        if n["type"] != "subProcess":
            continue
        nid = xml_id(n["id"])
        a(f'  <bpmndi:BPMNDiagram id="{nid}_diagram">')
        a(f'    <bpmndi:BPMNPlane id="{nid}_plane" bpmnElement="{nid}">')
        a(f'      <bpmndi:BPMNShape id="{nid}_start_di" bpmnElement="{nid}_start">{bounds(180, 160, 36, 36)}</bpmndi:BPMNShape>')
        a(f'      <bpmndi:BPMNShape id="{nid}_end_di" bpmnElement="{nid}_end">{bounds(400, 160, 36, 36)}</bpmndi:BPMNShape>')
        a(f'      <bpmndi:BPMNEdge id="{nid}_flow_di" bpmnElement="{nid}_flow"><di:waypoint x="216" y="178" /><di:waypoint x="400" y="178" /></bpmndi:BPMNEdge>')
        a('    </bpmndi:BPMNPlane>')
        a('  </bpmndi:BPMNDiagram>')
    a('</bpmn:definitions>')
    return "\n".join(x for x in L if x)


# ----------------------------------------------------------------------------
# SVG drawing (black and white)
# ----------------------------------------------------------------------------
class SVG:
    def __init__(self, w, h):
        self.w, self.h, self.el = w, h, []

    def add(self, s):
        self.el.append(s)

    def text(self, x, y, t, size=13, weight=400, anchor="middle", italic=False, lh=1.25):
        lines = t.split("\n")
        y0 = y - (len(lines) - 1) * size * lh / 2
        st = ' font-style="italic"' if italic else ""
        for i, ln in enumerate(lines):
            self.add(f'<text x="{x:.1f}" y="{y0 + i * size * lh:.1f}" font-family="{FONT}" font-size="{size}" '
                     f'font-weight="{weight}" text-anchor="{anchor}" dominant-baseline="central" fill="{INK}"{st}>{esc(ln)}</text>')

    def vtext(self, x, y, t, size=13, weight=500):
        lines = t.split("\n")
        for i, ln in enumerate(lines):
            dx = (i - (len(lines) - 1) / 2) * size * 1.25
            self.add(f'<text transform="translate({x + dx:.1f},{y:.1f}) rotate(-90)" font-family="{FONT}" font-size="{size}" '
                     f'font-weight="{weight}" text-anchor="middle" dominant-baseline="central" fill="{INK}">{esc(ln)}</text>')

    def render(self):
        defs = f'''<defs>
<marker id="arr" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>
<marker id="arrO" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#fff" stroke="{INK}" stroke-width="1.2"/></marker>
<marker id="circ" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="8" markerHeight="8"><circle cx="5" cy="5" r="3.5" fill="#fff" stroke="{INK}" stroke-width="1.2"/></marker>
</defs>'''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:.0f}" height="{self.h:.0f}" '
                f'viewBox="0 0 {self.w:.0f} {self.h:.0f}">{defs}<rect width="100%" height="100%" fill="#fff"/>'
                + "".join(self.el) + "</svg>")


NBSP = "\u00a0"


def keep_together(s):
    """Never break a line between a currency and its amount, or an amount and its unit."""
    s = re.sub(r"(R\$|US\$|\$|€|£)\s+(?=\d)", lambda mt: mt.group(1) + NBSP, s)
    s = re.sub(r"(\d)\s+(?=(mil|milhão|milhões|bilhão|k|mi|h|min|dias?|days?|horas?|hours?|semanas?|weeks?|meses|months?|anos?|years?|%)\b)",
               lambda mt: mt.group(1) + NBSP, s, flags=re.I)
    return s


def wrap(s, width):
    if "\n" in s:
        return s
    return "\n".join(textwrap.wrap(keep_together(s), width=width, break_long_words=False)) or s


def draw(m, geo):
    pos, nodes = geo["pos"], geo["nodes"]
    d = SVG(geo["w"], geo["h"])
    # external pools
    for e in m["external"]:
        x, y, w, h = geo["ext"][e["id"]]
        d.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
        d.text(x + w / 2, y + h / 2, e.get("name", ""), 15, 600)
    # main pool and lanes
    px, py, pw, ph = geo["pool"]
    d.add(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
    d.add(f'<line x1="{px + POOL_LABEL_W}" y1="{py}" x2="{px + POOL_LABEL_W}" y2="{py + ph}" stroke="{INK}" stroke-width="1.6"/>')
    d.vtext(px + POOL_LABEL_W / 2, py + ph / 2, wrap(m["pool"], 40), 15, 600)
    named_lanes = len(m["lanes"]) > 1 or m["lanes"][0].get("name")
    for i, l in enumerate(m["lanes"]):
        ly, lh = geo["lanes"][l["id"]]
        if i:
            d.add(f'<line x1="{px + POOL_LABEL_W}" y1="{ly}" x2="{px + pw}" y2="{ly}" stroke="{INK}" stroke-width="1.1"/>')
        if named_lanes:
            d.add(f'<line x1="{px + POOL_LABEL_W + LANE_LABEL_W}" y1="{ly}" x2="{px + POOL_LABEL_W + LANE_LABEL_W}" y2="{ly + lh}" stroke="{INK}" stroke-width="1.1"/>')
            d.vtext(px + POOL_LABEL_W + LANE_LABEL_W / 2, ly + lh / 2, wrap(l.get("name", ""), max(10, int(lh / 9))), 12.5)

    # flows first (under shapes)
    gw_out = defaultdict(int)
    for f in m["flows"]:
        pts = geo["edges"][f["id"]]
        dd = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        d.add(f'<path d="{dd}" fill="none" stroke="{INK}" stroke-width="1.5" marker-end="url(#arr)"/>')
        if f["name"]:
            (x1, y1), (x2, y2) = pts[0], pts[1]
            if abs(x1 - x2) < 1:   # vertical first segment
                lx, ly, anc = x1 + 8, y1 + (14 if y2 > y1 else -14), "start"
            else:
                lx, ly, anc = x1 + 12, y1 - 12, "start"
            d.text(lx, ly, f["name"], 12, 500, anchor=anc)
    msg_label_x = []
    for f in m["messages"]:
        pts = geo["msg_edges"][f["id"]]
        ext_end = pts[0] if f["from"] in geo["ext"] else pts[-1]
        msg_label_x.append(ext_end[0])
    for f in m["messages"]:
        pts = geo["msg_edges"][f["id"]]
        dd = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        d.add(f'<path d="{dd}" fill="none" stroke="{INK}" stroke-width="1.3" stroke-dasharray="7,5" marker-start="url(#circ)" marker-end="url(#arrO)"/>')
        if f["name"]:
            ext_end = pts[0] if f["from"] in geo["ext"] else pts[-1]
            x1, y1, y2 = ext_end[0], pts[0][1], pts[-1][1]
            # label in the gap between pools
            gap_y = None
            for e in m["external"]:
                ex, ey, ew, eh = geo["ext"][e["id"]]
                if e["id"] in (f["from"], f["to"]):
                    gap_y = ey + eh + EXT_GAP / 2 if ey < py else ey - EXT_GAP / 2
            ly = gap_y if gap_y else (y1 + y2) / 2
            crowded = any(0 < ox - x1 < 7.2 * len(f["name"]) + 20 for ox in msg_label_x)
            if crowded:
                d.text(x1 - 8, ly, f["name"], 12, 500, anchor="end", italic=True)
            else:
                d.text(x1 + 8, ly, f["name"], 12, 500, anchor="start", italic=True)
    for k, pts in geo["assoc_edges"].items():
        dd = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        d.add(f'<path d="{dd}" fill="none" stroke="{INK}" stroke-width="1.1" stroke-dasharray="2,4"/>')

    for an in m["annotations"]:
        x, y, w, h = geo["ann"][an["id"]]
        d.add(f'<path d="M{x + 14},{y} h-14 v{h} h14" fill="none" stroke="{INK}" stroke-width="1.2"/>')
        d.text(x + 8, y + h / 2, wrap(an["text"], 26), 11.5, 400, anchor="start", italic=True)
    # shapes
    for n in m["nodes"]:
        if n["id"] not in pos:
            continue
        cx, cy, w, h = pos[n["id"]]
        t = n["type"]
        if t in TASKS:
            x, y = cx - w / 2, cy - h / 2
            sw = 3.2 if t == "callActivity" else 1.6
            d.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#fff" stroke="{INK}" stroke-width="{sw}"/>')
            icon = t not in ("task", "subProcess", "callActivity")
            lab = wrap(n["name"], 19)
            dy = (10 if "\n" in lab else 6) if icon else 0
            d.text(cx, cy + dy - (5 if t in ("subProcess", "callActivity") else 0), lab, 12.5)
            ix, iy = x + 14, y + 13
            if t == "userTask":
                d.add(f'<circle cx="{ix}" cy="{iy - 3}" r="4" fill="none" stroke="{INK}" stroke-width="1.2"/><path d="M{ix - 7},{iy + 9} q7,-11 14,0" fill="none" stroke="{INK}" stroke-width="1.2"/>')
            elif t == "serviceTask":
                d.add(f'<circle cx="{ix}" cy="{iy}" r="6.5" fill="none" stroke="{INK}" stroke-width="1.2" stroke-dasharray="3,2"/><circle cx="{ix}" cy="{iy}" r="2.5" fill="none" stroke="{INK}" stroke-width="1.2"/>')
            elif t == "sendTask":
                d.add(f'<rect x="{ix - 7}" y="{iy - 6}" width="15" height="10" fill="{INK}"/><path d="M{ix - 7},{iy - 6} l7.5,5.5 l7.5,-5.5" stroke="#fff" fill="none" stroke-width="1.1"/>')
            elif t == "receiveTask":
                d.add(f'<rect x="{ix - 7}" y="{iy - 6}" width="15" height="10" fill="#fff" stroke="{INK}" stroke-width="1.1"/><path d="M{ix - 7},{iy - 6} l7.5,5.5 l7.5,-5.5" stroke="{INK}" fill="none" stroke-width="1.1"/>')
            elif t == "manualTask":
                d.add(f'<path d="M{ix - 7},{iy + 4} v-6 l4,-4 l1,3 h8 v2 h-6 h7 v2 h-7 h6 v2 h-6 h5 v1 z" fill="none" stroke="{INK}" stroke-width="1"/>')
            elif t == "businessRuleTask":
                d.add(f'<rect x="{ix - 8}" y="{iy - 6}" width="16" height="12" fill="#fff" stroke="{INK}" stroke-width="1"/><path d="M{ix - 8},{iy - 2} h16 M{ix - 3},{iy - 2} v8" stroke="{INK}" stroke-width="1"/>')
            elif t == "scriptTask":
                d.add(f'<path d="M{ix - 5},{iy - 7} h10 q-4,3 0,7 q4,4 0,7 h-10 q4,-3 0,-7 q-4,-4 0,-7 z" fill="none" stroke="{INK}" stroke-width="1"/>')
            if t in ("subProcess", "callActivity"):
                d.add(f'<rect x="{cx - 7}" y="{y + h - 17}" width="14" height="14" fill="#fff" stroke="{INK}" stroke-width="1.2"/><path d="M{cx - 4},{y + h - 10} h8 M{cx},{y + h - 14} v8" stroke="{INK}" stroke-width="1.2"/>')
        elif t in GATEWAYS:
            a_ = w / 2
            d.add(f'<path d="M{cx},{cy - a_} L{cx + a_},{cy} L{cx},{cy + a_} L{cx - a_},{cy} z" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
            if t == "exclusiveGateway":
                k = 8
                d.add(f'<path d="M{cx - k},{cy - k} L{cx + k},{cy + k} M{cx + k},{cy - k} L{cx - k},{cy + k}" stroke="{INK}" stroke-width="3.2"/>')
            elif t == "parallelGateway":
                k = 11
                d.add(f'<path d="M{cx - k},{cy} h{2 * k} M{cx},{cy - k} v{2 * k}" stroke="{INK}" stroke-width="3.2"/>')
            elif t == "inclusiveGateway":
                d.add(f'<circle cx="{cx}" cy="{cy}" r="10" fill="none" stroke="{INK}" stroke-width="2.6"/>')
            elif t == "eventBasedGateway":
                d.add(f'<circle cx="{cx}" cy="{cy}" r="13" fill="none" stroke="{INK}" stroke-width="1.1"/><circle cx="{cx}" cy="{cy}" r="10" fill="none" stroke="{INK}" stroke-width="1.1"/>'
                      f'<path d="M{cx},{cy - 6} l6,4 l-2,7 h-8 l-2,-7 z" fill="none" stroke="{INK}" stroke-width="1.1"/>')
            if n["name"]:
                def port_used(py):
                    return any((abs(p[0][0] - cx) < 1 and abs(p[0][1] - py) < 1) or (abs(p[-1][0] - cx) < 1 and abs(p[-1][1] - py) < 1)
                               for p in geo["edges"].values())
                lab = wrap(n["name"], 24)
                nl = lab.count("\n") + 1
                if not port_used(cy - a_):
                    d.text(cx, cy - a_ - 10 - nl * 8, lab, 12.5, 500)
                elif not port_used(cy + a_):
                    d.text(cx, cy + a_ + 10 + nl * 8, lab, 12.5, 500)
                else:
                    d.text(cx - a_ / 2 - 6, cy - a_ / 2 - 14, lab, 12.5, 500, anchor="end")
        elif t in EVENTS:
            r = w / 2
            sw = {"startEvent": 1.6, "endEvent": 4}.get(t, 1.4)
            dash = ' stroke-dasharray="5,3"' if (t == "boundaryEvent" and not n.get("interrupting", True)) or (t == "startEvent" and n.get("interrupting") is False) else ""
            d.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="{INK}" stroke-width="{sw}"{dash}/>')
            if t in ("intermediateCatchEvent", "intermediateThrowEvent", "boundaryEvent"):
                d.add(f'<circle cx="{cx}" cy="{cy}" r="{r - 4}" fill="none" stroke="{INK}" stroke-width="1.2"{dash}/>')
            throw = t in ("endEvent", "intermediateThrowEvent")
            mk = n.get("marker")
            if mk == "message":
                fill = INK if throw else "#fff"
                line = "#fff" if throw else INK
                d.add(f'<rect x="{cx - 8}" y="{cy - 5.5}" width="16" height="11" fill="{fill}" stroke="{INK}" stroke-width="1.1"/><path d="M{cx - 8},{cy - 5.5} l8,6 l8,-6" fill="none" stroke="{line}" stroke-width="1.1"/>')
            elif mk == "timer":
                d.add(f'<circle cx="{cx}" cy="{cy}" r="{r - 8}" fill="#fff" stroke="{INK}" stroke-width="1.2"/><path d="M{cx},{cy - 6} v6 l4,3" stroke="{INK}" stroke-width="1.2" fill="none"/>')
            elif mk == "error":
                fill = INK if throw else "none"
                d.add(f'<path d="M{cx - 7},{cy + 7} l3,-12 l4,7 l3,-9 l-2,13 l-4,-7 z" fill="{fill}" stroke="{INK}" stroke-width="1.1"/>')
            elif mk == "signal":
                fill = INK if throw else "none"
                d.add(f'<path d="M{cx},{cy - 9} l8,14 h-16 z" fill="{fill}" stroke="{INK}" stroke-width="1.2"/>')
            elif mk == "terminate":
                d.add(f'<circle cx="{cx}" cy="{cy}" r="{r - 7}" fill="{INK}"/>')
            elif mk == "escalation":
                fill = INK if throw else "none"
                d.add(f'<path d="M{cx},{cy - 9} l6,15 l-6,-5 l-6,5 z" fill="{fill}" stroke="{INK}" stroke-width="1.2"/>')
            elif mk == "conditional":
                d.add(f'<rect x="{cx - 6}" y="{cy - 8}" width="12" height="16" fill="#fff" stroke="{INK}" stroke-width="1.1"/><path d="M{cx - 4},{cy - 4} h8 M{cx - 4},{cy} h8 M{cx - 4},{cy + 4} h8" stroke="{INK}" stroke-width="1"/>')
            if n["name"]:
                if t == "boundaryEvent":
                    d.text(cx - r - 4, cy + r + 8, wrap(n["name"], 18), 11.5, 400, anchor="end", italic=True)
                else:
                    d.text(cx, cy + r + 20, wrap(n["name"], 18), 12)
        elif t == "dataObject":
            d.add(f'<path d="M{cx - 18},{cy - 25} h26 l10,10 v40 h-36 z M{cx + 8},{cy - 25} v10 h10" fill="#fff" stroke="{INK}" stroke-width="1.3"/>')
            if n["name"]:
                lab = wrap(n["name"], 18)
                d.text(cx, cy + h / 2 + 12 + lab.count("\n") * 11.5 * 1.25 / 2, lab, 11.5)
        elif t == "dataStore":
            d.add(f'<path d="M{cx - 24},{cy - 16} v32 a24,7 0 0 0 48,0 v-32" fill="#fff" stroke="{INK}" stroke-width="1.3"/><ellipse cx="{cx}" cy="{cy - 16}" rx="24" ry="7" fill="#fff" stroke="{INK}" stroke-width="1.3"/>')
            if n["name"]:
                lab = wrap(n["name"], 18)
                d.text(cx, cy + h / 2 + 14 + lab.count("\n") * 11.5 * 1.25 / 2, lab, 11.5)
    return d.render()


MAX_PNG_SIDE = 4000   # keeps the image previewable and shareable in chat apps


def to_png(svg_path, png_path, scale=2, size=None):
    if size:
        scale = min(scale, MAX_PNG_SIDE / max(size))
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-z", str(scale), "-o", png_path, svg_path], check=True)
        return True
    try:
        import cairosvg  # type: ignore
        cairosvg.svg2png(url=svg_path, write_to=png_path, scale=scale)
        return True
    except Exception:
        return False


# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("--out", default=".")
    ap.add_argument("--name", default=None)
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--lint-only", action="store_true")
    args = ap.parse_args()

    try:
        m = load(args.model)
    except (ValueError, ModelError) as e:
        print(f"MODEL ERROR: {e}")
        sys.exit(2)
    errs = structural_errors(m)
    if errs:
        print("MODEL ERRORS (fix these before building):")
        for e in errs:
            print(f"  - {e}")
        sys.exit(2)

    report = style_report(m)
    order = {"error": 0, "warning": 1, "tip": 2}
    report.sort(key=lambda x: order[x[0]])
    print("STYLE REPORT")
    if not report:
        print("  No problems found.")
    for lvl, msg in report:
        print(f"  [{lvl.upper()}] {msg}")
    if args.lint_only:
        sys.exit(1 if any(l == "error" for l, _ in report) else 0)

    geo = layout(m)
    os.makedirs(args.out, exist_ok=True)
    base = args.name or os.path.splitext(os.path.basename(args.model))[0]
    bpmn_path = os.path.join(args.out, base + ".bpmn")
    svg_path = os.path.join(args.out, base + ".svg")
    with open(bpmn_path, "w", encoding="utf-8") as f:
        f.write(bpmn_xml(m, geo))
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(draw(m, geo))
    print("\nFILES")
    print(f"  {bpmn_path}")
    print(f"  {svg_path}")
    if not args.no_png:
        png_path = os.path.join(args.out, base + ".png")
        if to_png(svg_path, png_path, size=(geo["w"], geo["h"])):
            print(f"  {png_path}")
        else:
            print("  (PNG skipped: no SVG converter found; the SVG opens in any browser)")


if __name__ == "__main__":
    main()
