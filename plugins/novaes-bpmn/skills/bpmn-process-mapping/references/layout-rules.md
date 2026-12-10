# Layout rules: where every shape and line goes

Follow these rules exactly. They produce a clean diagram that opens correctly in Camunda Modeler, bpmn-js and other BPMN 2.0 tools, and the same coordinates are used for the SVG drawing, so both match.

All numbers are pixels. x grows to the right, y grows downwards.

## Step 1: give every element a column, a lane and a row

Work this out in a small table before writing any XML (id, type, lane, column, row).

1. **Column (`col`)**: the start event is column 0. Walk the happy path first (always follow the first answer you listed out of each gateway): each next element is the previous column + 1.
2. Then place the other paths: an element's column is its predecessor's column + 1. An element with several predecessors (a merge gateway) takes the highest predecessor column + 1, and the elements after it move right accordingly.
3. An element reached by going back (a rework loop) keeps the column it already has. The loop is drawn as a "back edge" (rule R5).
4. **Lane**: the role that does the work.
5. **Row**: 0 by default. If two elements end up in the same lane and the same column, the one that is not on the happy path goes to row 1 (then 2...). The target of a boundary event in the same lane as its task goes one row below the task.
6. Keep the happy path in row 0 of its lanes. If another element would take its place, move that element to row 1.

## Step 2: canvas, pools and lanes

- External pools placed **above** the main pool: x = 40, y = 40 + 120 × i (i = 0, 1, ...), height 60.
- Main pool: x = 40, y = Y0 = 40 + 120 × (number of external pools above).
- Lane height = 160 + 130 × (number of rows in that lane − 1). Lanes are stacked from Y0 in the order listed.
- Pool height = sum of lane heights. Lanes: x = 70, width = pool width − 30.
- Pool width = 200 + 180 × (highest column) + 120 − 40.
- External pools placed **below**: x = 40, y = Y0 + pool height + 60 + 120 × i, height 60, same width as the main pool.

## Step 3: shape positions

Centre of an element: **cx = 200 + 180 × col**, **cy = lane top + 80 + 130 × row**.

| Element | Width × height | Bounds |
|---|---|---|
| Task, sub-process | 120 × 80 | x = cx − 60, y = cy − 40 |
| Gateway | 50 × 50 | x = cx − 25, y = cy − 25 |
| Event | 36 × 36 | x = cx − 18, y = cy − 18 |
| Boundary event | 36 × 36 | x = task x + 70, y = task y + 62 (sits on the bottom edge of the task, towards the right) |

Ports of a shape with bounds (x, y, w, h): right = (x + w, y + h/2), left = (x, y + h/2), top = (x + w/2, y), bottom = (x + w/2, y + h).

## Step 4: sequence flow waypoints

Check the rules in this order and use the first that applies. (s = source, t = target, sx/sy and tx/ty = their centres; "bottom of s" is the middle of the bottom edge of s, and the same for top, left and right.)

- **R6, from a boundary event**: bottom of s → (sx, ty) → left of t.
- **R5, back edge** (t's column ≤ s's column):
  - same lane: bottom of s → (sx, Y) → (tx, Y) → bottom of t, with Y = lane bottom − 15;
  - s's lane above t's lane: top of s → (sx, Y) → (tx, Y) → top of t, with Y = top of s's lane + 15;
  - s's lane below t's lane: bottom of s → (sx, Y) → (tx, Y) → bottom of t, with Y = bottom of s's lane − 15.
- **R3, into a merge gateway** (t is a gateway with 2+ incoming flows) at a different height:
  - if s is a gateway: leave by top of s (t above) or bottom of s (t below) → (sx, Ym) → (tx, Ym) → bottom of t (t above) or top of t (t below), with Ym = ty + 55 if t is above, ty − 55 if below;
  - otherwise: right of s → (tx, sy) → top of t (t below) or bottom of t (t above).
- **R1, same height**: right of s → left of t.
- **R2, from a gateway to another height**: bottom of s (t below) or top of s (t above) → (sx, ty) → left of t. Use each side of a gateway only once; if that side is taken, use R4.
- **R4, everything else**: right of s → (X, sy) → (X, ty) → left of t, with X = left edge x of t − 30.

Finally, look at every line: if a segment passes through a shape that is not its source or target, move the element that causes it one row down or one column right, recompute and check again.

## Step 5: message flows

Between an element of the main pool and an external pool: a vertical line at the element's cx.

- pool above: from the element's top to the pool's bottom edge (y + 60);
- pool below: from the element's bottom to the pool's top edge.

The waypoints go from the source to the target (pool → element or element → pool). If the line would cross another shape, shift it 20 px left or right with a short horizontal step next to the element.

## Labels

Do not write label positions for events, gateways or flows: BPMN modelers place them automatically. In the SVG, follow `svg-drawing.md`.

## Worked example

`bpmn-xml-template.md` contains a complete file produced with these rules (vacation approval, 3 lanes, 7 elements). Copy its structure.
