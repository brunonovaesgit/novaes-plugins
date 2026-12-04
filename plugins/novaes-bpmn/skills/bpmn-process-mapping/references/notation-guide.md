# Which BPMN element, when

BPMN is a notation (OMG BPMN 2.0.2, also ISO/IEC 19510:2013): a shared graphical language for processes. It is not a framework or a method, and using it needs no certification. A small set of elements covers most business diagrams.

## Events (circles): something happens

| Element | Everyday example |
|---|---|
| Start, plain | "Employee decides to request vacation" |
| Start, message | "Order received from the customer" |
| Start, timer | "Every 1st business day of the month" |
| Intermediate timer (catch) | "Wait 2 days for the signed contract" |
| Intermediate message (catch) | "Wait for the customer's documents" |
| Boundary timer, interrupting | "If not approved in 5 days, cancel the request" |
| Boundary timer, non-interrupting (dashed) | "After 24 h, remind the approver (approval continues)" |
| Boundary error | "Payment rejected by the bank" |
| End, plain | "Vacation approved" |
| End, message | "Customer notified" |
| End, terminate | Stops every path still running (use rarely) |

## Activities (rounded boxes): work is done

| Element | Example |
|---|---|
| User task | "Review the claim" in the claims system |
| Manual task | "Sign the paper contract" |
| Service task | "Check the credit bureau" |
| Send / receive task | "Send the quote" / "Receive the purchase order" |
| Business rule task | "Calculate the risk score" |
| Sub-process (collapsed, +) | "Onboard the supplier", detailed elsewhere |

Name every activity verb + object. "Analysis" is a department; "Analyse the claim" is work.

## Gateways (diamonds): the flow splits or joins

| Element | Splitting | Joining |
|---|---|---|
| Exclusive (X) | Only one path: "Amount above R$ 5,000? Yes / No" | Continue when any one path arrives |
| Parallel (+) | All paths at once: create e-mail, deliver laptop, book induction | Wait for all paths |
| Inclusive (O) | One or more: book flight? hotel? car? | Wait for the paths that were started |
| Event-based | Whichever happens first: reply received or 5 days passed | |

A gateway does not decide; a task before it does. The gateway routes on the result.

## Connections

- **Sequence flow** (solid arrow): order of work inside a pool.
- **Message flow** (dashed, circle to open arrow): communication between pools (customer, supplier, another company).
- **Association** (dotted): links notes or data to elements.

## Pools and lanes

- **Pool**: a participant (your company, the customer, a supplier). Outside parties are usually drawn as empty pools.
- **Lane**: a role inside the pool (analyst, manager, system). Lanes by role, not by person or department name.

## BPMN, UML, DFD: which one?

- BPMN: who does what, in what order, and what happens when something goes wrong.
- UML (activity, sequence, class diagrams): how software is built inside.
- DFD (data flow diagram): where information comes from, how it is transformed and where it is stored; no order or decisions.
