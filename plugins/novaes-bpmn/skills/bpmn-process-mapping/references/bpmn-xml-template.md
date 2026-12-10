# Writing the BPMN 2.0 file

A `.bpmn` file is XML with two parts: the **model** (what happens: participants, lanes, elements, flows) and the **diagram** (where each shape and line is drawn, from `layout-rules.md`). Every element of the model needs its shape or edge in the diagram, or tools will not show it.

## Structure, in this order

1. `bpmn:definitions` with the namespaces exactly as in the example.
2. `bpmn:collaboration`: one `bpmn:participant` for the main pool (with `processRef`), one per external pool (without `processRef`), then every `bpmn:messageFlow`.
3. `bpmn:process` (`isExecutable="false"`): the `bpmn:laneSet` listing each element's id under its lane (`bpmn:flowNodeRef`), then every element with its `bpmn:incoming` / `bpmn:outgoing` flow ids, then every `bpmn:sequenceFlow`.
4. `bpmndi:BPMNDiagram` with one `bpmndi:BPMNPlane` pointing at the collaboration: a `BPMNShape` for the main pool, each lane, each external pool and each element; a `BPMNEdge` with waypoints for each sequence flow and message flow.

## Rules that make the file valid

- Ids are unique, start with a letter and contain only letters, digits, `_`, `-` or `.`. Use short readable ids (`review`, `gwApproved`, `Flow_3`).
- Every `sourceRef` and `targetRef` points to an existing id. Every flow id listed as `incoming` / `outgoing` exists.
- Escape `&` as `&amp;`, `<` as `&lt;`, `"` as `&quot;` inside names.
- Pools and lanes have `isHorizontal="true"`. Exclusive gateways have `isMarkerVisible="true"`.
- Message flows connect two different pools (an external pool and an element of the main pool), never two elements of the same pool.
- Boundary events are siblings of the task in the process, with `attachedToRef="taskId"`; add `cancelActivity="false"` when the task continues (dashed border).

## Namespaces

The example below writes the namespace values as `NS_...` names so this guide stays free of web addresses. In the file you write, replace each one with the standard value that every BPMN 2.0 file uses, defined by the OMG BPMN 2.0.2 specification. You know these values; write them exactly, starting with the `http` scheme:

| Name in the example | Prefix | Standard value ends with |
|---|---|---|
| `NS_MODEL` | `bpmn` | `/spec/BPMN/20100524/MODEL` |
| `NS_BPMNDI` | `bpmndi` | `/spec/BPMN/20100524/DI` |
| `NS_DC` | `dc` | `/spec/DD/20100524/DC` |
| `NS_DI` | `di` | `/spec/DD/20100524/DI` |
| (only with `xsi:type`) | `xsi` | the W3C XML Schema instance namespace, `/2001/XMLSchema-instance` |

`NS_TARGET` (the `targetNamespace`) can be any URI; use `urn:process:bpmn`. Never leave an `NS_` name in the file: it would not open in any tool.

## Complete example (vacation approval)

Produced with `layout-rules.md`: start event and task in column 0 and 1 (Employee lane), review and decision in columns 2 and 3 (Manager), registration in column 4 and its end in column 5 (HR), rejection end in column 4 of the Manager lane.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="NS_MODEL" xmlns:bpmndi="NS_BPMNDI" xmlns:dc="NS_DC" xmlns:di="NS_DI" id="Definitions_1" targetNamespace="NS_TARGET">
  <bpmn:collaboration id="Collaboration_1">
    <bpmn:participant id="Participant_1" name="Empresa" processRef="Process_1" />
  </bpmn:collaboration>
  <bpmn:process id="Process_1" name="Aprovação de férias" isExecutable="false">
    <bpmn:laneSet id="LaneSet_1">
      <bpmn:lane id="colab" name="Colaborador">
        <bpmn:flowNodeRef>start</bpmn:flowNodeRef>
        <bpmn:flowNodeRef>pedir</bpmn:flowNodeRef>
      </bpmn:lane>
      <bpmn:lane id="gestor" name="Gestor">
        <bpmn:flowNodeRef>analisar</bpmn:flowNodeRef>
        <bpmn:flowNodeRef>gw</bpmn:flowNodeRef>
        <bpmn:flowNodeRef>recusado</bpmn:flowNodeRef>
      </bpmn:lane>
      <bpmn:lane id="rh" name="RH">
        <bpmn:flowNodeRef>registrar</bpmn:flowNodeRef>
        <bpmn:flowNodeRef>fim1</bpmn:flowNodeRef>
      </bpmn:lane>
    </bpmn:laneSet>
    <bpmn:startEvent id="start" name="Necessidade de férias">
      <bpmn:outgoing>Flow_1</bpmn:outgoing>
    </bpmn:startEvent>
    <bpmn:userTask id="pedir" name="Solicitar férias">
      <bpmn:incoming>Flow_1</bpmn:incoming>
      <bpmn:outgoing>Flow_2</bpmn:outgoing>
    </bpmn:userTask>
    <bpmn:userTask id="analisar" name="Analisar pedido de férias">
      <bpmn:incoming>Flow_2</bpmn:incoming>
      <bpmn:outgoing>Flow_3</bpmn:outgoing>
    </bpmn:userTask>
    <bpmn:exclusiveGateway id="gw" name="Pedido aprovado?">
      <bpmn:incoming>Flow_3</bpmn:incoming>
      <bpmn:outgoing>Flow_4</bpmn:outgoing>
      <bpmn:outgoing>Flow_5</bpmn:outgoing>
    </bpmn:exclusiveGateway>
    <bpmn:userTask id="registrar" name="Registrar férias">
      <bpmn:incoming>Flow_4</bpmn:incoming>
      <bpmn:outgoing>Flow_6</bpmn:outgoing>
    </bpmn:userTask>
    <bpmn:endEvent id="fim1" name="Férias registradas">
      <bpmn:incoming>Flow_6</bpmn:incoming>
    </bpmn:endEvent>
    <bpmn:endEvent id="recusado" name="Pedido recusado">
      <bpmn:incoming>Flow_5</bpmn:incoming>
    </bpmn:endEvent>
    <bpmn:sequenceFlow id="Flow_1" name="" sourceRef="start" targetRef="pedir" />
    <bpmn:sequenceFlow id="Flow_2" name="" sourceRef="pedir" targetRef="analisar" />
    <bpmn:sequenceFlow id="Flow_3" name="" sourceRef="analisar" targetRef="gw" />
    <bpmn:sequenceFlow id="Flow_4" name="Sim" sourceRef="gw" targetRef="registrar" />
    <bpmn:sequenceFlow id="Flow_5" name="Não" sourceRef="gw" targetRef="recusado" />
    <bpmn:sequenceFlow id="Flow_6" name="" sourceRef="registrar" targetRef="fim1" />
  </bpmn:process>
  <bpmndi:BPMNDiagram id="BPMNDiagram_1">
    <bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="Collaboration_1">
      <bpmndi:BPMNShape id="Participant_1_di" bpmnElement="Participant_1" isHorizontal="true"><dc:Bounds x="40" y="40" width="1180" height="480" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="colab_di" bpmnElement="colab" isHorizontal="true"><dc:Bounds x="70" y="40" width="1150" height="160" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="gestor_di" bpmnElement="gestor" isHorizontal="true"><dc:Bounds x="70" y="200" width="1150" height="160" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="rh_di" bpmnElement="rh" isHorizontal="true"><dc:Bounds x="70" y="360" width="1150" height="160" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="start_di" bpmnElement="start"><dc:Bounds x="182" y="102" width="36" height="36" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="pedir_di" bpmnElement="pedir"><dc:Bounds x="320" y="80" width="120" height="80" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="analisar_di" bpmnElement="analisar"><dc:Bounds x="500" y="240" width="120" height="80" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="gw_di" bpmnElement="gw" isMarkerVisible="true"><dc:Bounds x="715" y="255" width="50" height="50" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="registrar_di" bpmnElement="registrar"><dc:Bounds x="860" y="400" width="120" height="80" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="fim1_di" bpmnElement="fim1"><dc:Bounds x="1082" y="422" width="36" height="36" /></bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="recusado_di" bpmnElement="recusado"><dc:Bounds x="902" y="262" width="36" height="36" /></bpmndi:BPMNShape>
      <bpmndi:BPMNEdge id="Flow_1_di" bpmnElement="Flow_1"><di:waypoint x="218" y="120" /><di:waypoint x="320" y="120" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="Flow_2_di" bpmnElement="Flow_2"><di:waypoint x="440" y="120" /><di:waypoint x="470" y="120" /><di:waypoint x="470" y="280" /><di:waypoint x="500" y="280" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="Flow_3_di" bpmnElement="Flow_3"><di:waypoint x="620" y="280" /><di:waypoint x="715" y="280" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="Flow_4_di" bpmnElement="Flow_4"><di:waypoint x="740" y="305" /><di:waypoint x="740" y="440" /><di:waypoint x="860" y="440" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="Flow_5_di" bpmnElement="Flow_5"><di:waypoint x="765" y="280" /><di:waypoint x="902" y="280" /></bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="Flow_6_di" bpmnElement="Flow_6"><di:waypoint x="980" y="440" /><di:waypoint x="1082" y="440" /></bpmndi:BPMNEdge>
    </bpmndi:BPMNPlane>
  </bpmndi:BPMNDiagram>
</bpmn:definitions>
```

## Snippets for other elements

Event markers go inside the event:

```xml
<bpmn:startEvent id="start" name="Order received">
  <bpmn:outgoing>Flow_1</bpmn:outgoing>
  <bpmn:messageEventDefinition id="start_def" />
</bpmn:startEvent>

<bpmn:intermediateCatchEvent id="wait2d" name="2 days">
  <bpmn:incoming>Flow_7</bpmn:incoming>
  <bpmn:outgoing>Flow_8</bpmn:outgoing>
  <bpmn:timerEventDefinition id="wait2d_def">
    <bpmn:timeDuration xsi:type="bpmn:tFormalExpression">P2D</bpmn:timeDuration>
  </bpmn:timerEventDefinition>
</bpmn:intermediateCatchEvent>
```

When you use `xsi:type`, add `xmlns:xsi` with the standard XML Schema instance namespace (see "Namespaces") to `bpmn:definitions`. Other markers: `errorEventDefinition`, `signalEventDefinition`, `escalationEventDefinition`, `conditionalEventDefinition` (with an empty `<bpmn:condition xsi:type="bpmn:tFormalExpression" />` inside), `terminateEventDefinition` (end events only).

Non-interrupting boundary timer on a task:

```xml
<bpmn:boundaryEvent id="late" name="24 h" attachedToRef="review" cancelActivity="false">
  <bpmn:outgoing>Flow_9</bpmn:outgoing>
  <bpmn:timerEventDefinition id="late_def" />
</bpmn:boundaryEvent>
```

External pool and message flow (model and diagram):

```xml
<!-- in bpmn:collaboration -->
<bpmn:participant id="customer" name="Customer" />
<bpmn:messageFlow id="Message_1" name="Application" sourceRef="customer" targetRef="start" />

<!-- in bpmndi:BPMNPlane -->
<bpmndi:BPMNShape id="customer_di" bpmnElement="customer" isHorizontal="true"><dc:Bounds x="40" y="40" width="1180" height="60" /></bpmndi:BPMNShape>
<bpmndi:BPMNEdge id="Message_1_di" bpmnElement="Message_1"><di:waypoint x="200" y="100" /><di:waypoint x="200" y="222" /></bpmndi:BPMNEdge>
```

Data store read by a task:

```xml
<!-- in bpmn:process -->
<bpmn:dataStoreReference id="erp" name="ERP" />
<bpmn:serviceTask id="pay" name="Pay supplier">
  <bpmn:incoming>Flow_10</bpmn:incoming>
  <bpmn:outgoing>Flow_11</bpmn:outgoing>
  <bpmn:property id="pay_in" name="__targetRef_placeholder" />
  <bpmn:dataInputAssociation id="DataIn_1"><bpmn:sourceRef>erp</bpmn:sourceRef><bpmn:targetRef>pay_in</bpmn:targetRef></bpmn:dataInputAssociation>
</bpmn:serviceTask>

<!-- in bpmndi:BPMNPlane: place the store below the task, inside the same lane -->
<bpmndi:BPMNShape id="erp_di" bpmnElement="erp"><dc:Bounds x="..." y="..." width="50" height="50" /></bpmndi:BPMNShape>
<bpmndi:BPMNEdge id="DataIn_1_di" bpmnElement="DataIn_1"><di:waypoint x="..." y="..." /><di:waypoint x="..." y="..." /></bpmndi:BPMNEdge>
```

Text annotation linked to a task:

```xml
<bpmn:textAnnotation id="note1"><bpmn:text>Done twice a week</bpmn:text></bpmn:textAnnotation>
<bpmn:association id="Assoc_1" sourceRef="note1" targetRef="check" />
```

Collapsed sub-process. Give it a minimal inside (start and end) and a page of its own, so every tool accepts it; the detail goes in a separate diagram:

```xml
<!-- in bpmn:process -->
<bpmn:subProcess id="quote" name="Get supplier quotes">
  <bpmn:incoming>Flow_12</bpmn:incoming>
  <bpmn:outgoing>Flow_13</bpmn:outgoing>
  <bpmn:startEvent id="quote_start" name="Start"><bpmn:outgoing>quote_flow</bpmn:outgoing></bpmn:startEvent>
  <bpmn:endEvent id="quote_end" name="End"><bpmn:incoming>quote_flow</bpmn:incoming></bpmn:endEvent>
  <bpmn:sequenceFlow id="quote_flow" sourceRef="quote_start" targetRef="quote_end" />
</bpmn:subProcess>

<!-- in the main plane -->
<bpmndi:BPMNShape id="quote_di" bpmnElement="quote" isExpanded="false"><dc:Bounds x="..." y="..." width="120" height="80" /></bpmndi:BPMNShape>

<!-- after the main bpmndi:BPMNDiagram -->
<bpmndi:BPMNDiagram id="quote_diagram">
  <bpmndi:BPMNPlane id="quote_plane" bpmnElement="quote">
    <bpmndi:BPMNShape id="quote_start_di" bpmnElement="quote_start"><dc:Bounds x="180" y="160" width="36" height="36" /></bpmndi:BPMNShape>
    <bpmndi:BPMNShape id="quote_end_di" bpmnElement="quote_end"><dc:Bounds x="400" y="160" width="36" height="36" /></bpmndi:BPMNShape>
    <bpmndi:BPMNEdge id="quote_flow_di" bpmnElement="quote_flow"><di:waypoint x="216" y="178" /><di:waypoint x="400" y="178" /></bpmndi:BPMNEdge>
  </bpmndi:BPMNPlane>
</bpmndi:BPMNDiagram>
```

## Final check before delivering

Go through the file once more:

- [ ] Every element, lane, pool, sequence flow and message flow has its shape or edge in the diagram.
- [ ] Every flow id appears in its source's `outgoing` and its target's `incoming`.
- [ ] Every lane lists all its elements in `flowNodeRef` (boundary events and data stores are not listed).
- [ ] Coordinates match `layout-rules.md`, and the first and last waypoint of each edge touch the right ports.
- [ ] Names are escaped; the file starts with the XML declaration.
