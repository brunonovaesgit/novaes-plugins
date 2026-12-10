# Drawing the diagram as an SVG image

Draw the same diagram as an SVG so the user can see it right away, paste it into a document or print it. Use exactly the coordinates you computed for the `.bpmn` file (`layout-rules.md`): the picture and the file then match.

Style: black and white, clean, print friendly. Colour `#111`, white fills, font `Inter, Helvetica, Arial, sans-serif`.

## Canvas

Replace `NS_SVG` with the standard W3C SVG namespace (the value ending with `/2000/svg`); without it the image does not display.

Width = pool x + pool width + 40. Height = bottom of the lowest pool + 40.

```svg
<svg xmlns="NS_SVG" width="W" height="H" viewBox="0 0 W H">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#111"/></marker>
    <marker id="arrO" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#fff" stroke="#111" stroke-width="1.2"/></marker>
    <marker id="circ" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="8" markerHeight="8"><circle cx="5" cy="5" r="3.5" fill="#fff" stroke="#111" stroke-width="1.2"/></marker>
  </defs>
  <rect width="100%" height="100%" fill="#fff"/>
  <!-- pools and lanes, then flows, then shapes, then labels -->
</svg>
```

Draw in this order so lines go under shapes: pools and lanes, sequence and message flows, shapes, labels.

## Pools and lanes

Main pool with its name band (30 px) and lane name bands (30 px), with pool at (px, py, pw, ph):

```svg
<rect x="px" y="py" width="pw" height="ph" fill="#fff" stroke="#111" stroke-width="1.6"/>
<line x1="px+30" y1="py" x2="px+30" y2="py+ph" stroke="#111" stroke-width="1.6"/>
<text transform="translate(px+15, py+ph/2) rotate(-90)" text-anchor="middle" dominant-baseline="central" font-size="15" font-weight="600">Pool name</text>
<!-- for each lane at (lane top ly, height lh) -->
<line x1="px+30" y1="ly" x2="px+pw" y2="ly" stroke="#111" stroke-width="1.1"/>        <!-- skip for the first lane -->
<line x1="px+60" y1="ly" x2="px+60" y2="ly+lh" stroke="#111" stroke-width="1.1"/>
<text transform="translate(px+45, ly+lh/2) rotate(-90)" text-anchor="middle" dominant-baseline="central" font-size="12.5">Lane name</text>
```

External pool: a rectangle with the name centred.

```svg
<rect x="40" y="ey" width="pw" height="60" fill="#fff" stroke="#111" stroke-width="1.6"/>
<text x="40+pw/2" y="ey+30" text-anchor="middle" dominant-baseline="central" font-size="15" font-weight="600">Customer</text>
```

## Flows

Sequence flow (waypoints from the `.bpmn` file):

```svg
<path d="M x1,y1 L x2,y2 L x3,y3" fill="none" stroke="#111" stroke-width="1.5" marker-end="url(#arr)"/>
```

Message flow: dashed, small circle at the start, open arrow at the end.

```svg
<path d="M x1,y1 L x2,y2" fill="none" stroke="#111" stroke-width="1.3" stroke-dasharray="7,5" marker-start="url(#circ)" marker-end="url(#arrO)"/>
```

Message flow label: 12 px italic, in the gap between the two pools, 8 px to the right of the line.

Flow label (answers like "Yes" / "No"): 12 px, weight 500, 8 px to the right of the first segment and 12 px above it for a horizontal start, or 8 px right and 14 px along for a vertical start.

## Shapes (cx, cy = centre)

Task, with the name wrapped to about 16 characters per line, 12.5 px, centred:

```svg
<rect x="cx-60" y="cy-40" width="120" height="80" rx="10" fill="#fff" stroke="#111" stroke-width="1.6"/>
<text x="cx" y="cy" text-anchor="middle" dominant-baseline="central" font-size="12.5">Review request</text>
```

For two lines, write two `<text>` elements 15.6 px apart, centred on cy (+6 px lower when there is a type icon).

Task type icons, top-left corner (ix = task x + 14, iy = task y + 13):

```svg
<!-- user task -->
<circle cx="ix" cy="iy-3" r="4" fill="none" stroke="#111" stroke-width="1.2"/><path d="M ix-7,iy+9 q7,-11 14,0" fill="none" stroke="#111" stroke-width="1.2"/>
<!-- service task -->
<circle cx="ix" cy="iy" r="6.5" fill="none" stroke="#111" stroke-width="1.2" stroke-dasharray="3,2"/><circle cx="ix" cy="iy" r="2.5" fill="none" stroke="#111" stroke-width="1.2"/>
<!-- send task (filled envelope); receive task: same with fill #fff and dark lines -->
<rect x="ix-7" y="iy-6" width="15" height="10" fill="#111"/><path d="M ix-7,iy-6 l7.5,5.5 l7.5,-5.5" stroke="#fff" fill="none" stroke-width="1.1"/>
<!-- business rule task -->
<rect x="ix-8" y="iy-6" width="16" height="12" fill="#fff" stroke="#111" stroke-width="1"/><path d="M ix-8,iy-2 h16 M ix-3,iy-2 v8" stroke="#111" stroke-width="1"/>
```

Collapsed sub-process: the task shape plus a small square with "+" at the bottom centre:

```svg
<rect x="cx-7" y="cy+23" width="14" height="14" fill="#fff" stroke="#111" stroke-width="1.2"/><path d="M cx-4,cy+30 h8 M cx,cy+26 v8" stroke="#111" stroke-width="1.2"/>
```

Gateways (diamond, half-size 25), name centred above it (or below if a flow leaves from the top), 12.5 px, weight 500:

```svg
<path d="M cx,cy-25 L cx+25,cy L cx,cy+25 L cx-25,cy z" fill="#fff" stroke="#111" stroke-width="1.6"/>
<!-- exclusive: X -->
<path d="M cx-8,cy-8 L cx+8,cy+8 M cx+8,cy-8 L cx-8,cy+8" stroke="#111" stroke-width="3.2"/>
<!-- parallel: + -->
<path d="M cx-11,cy h22 M cx,cy-11 v22" stroke="#111" stroke-width="3.2"/>
<!-- inclusive: O -->
<circle cx="cx" cy="cy" r="10" fill="none" stroke="#111" stroke-width="2.6"/>
```

Events (radius 18), name centred 20 px below, 12 px:

```svg
<!-- start -->
<circle cx="cx" cy="cy" r="18" fill="#fff" stroke="#111" stroke-width="1.6"/>
<!-- end -->
<circle cx="cx" cy="cy" r="18" fill="#fff" stroke="#111" stroke-width="4"/>
<!-- intermediate and boundary: double ring (dashed for non-interrupting) -->
<circle cx="cx" cy="cy" r="18" fill="#fff" stroke="#111" stroke-width="1.4"/><circle cx="cx" cy="cy" r="14" fill="none" stroke="#111" stroke-width="1.2"/>
<!-- timer marker -->
<circle cx="cx" cy="cy" r="10" fill="#fff" stroke="#111" stroke-width="1.2"/><path d="M cx,cy-6 v6 l4,3" stroke="#111" stroke-width="1.2" fill="none"/>
<!-- message marker: white envelope when waiting (catch), black when sending (end/throw) -->
<rect x="cx-8" y="cy-5.5" width="16" height="11" fill="#fff" stroke="#111" stroke-width="1.1"/><path d="M cx-8,cy-5.5 l8,6 l8,-6" fill="none" stroke="#111" stroke-width="1.1"/>
<!-- error marker (filled on end events) -->
<path d="M cx-7,cy+7 l3,-12 l4,7 l3,-9 l-2,13 l-4,-7 z" fill="none" stroke="#111" stroke-width="1.1"/>
```

Boundary event label: 11.5 px italic, to the lower left of the circle.

## Size

Keep the longer side of the SVG under 4000 px. If the process needs more, split it into sub-processes (one diagram each). If a PNG is needed and the environment can convert SVG, convert at a scale that keeps the longer side under 4000 px; otherwise deliver the SVG, which opens in any browser.
