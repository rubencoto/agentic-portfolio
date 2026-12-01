# CintIA · Clinical operations

CintIA has two audiences. Patients use WhatsApp to request, confirm or reschedule an appointment. Clinic staff use a web copilot to inspect the schedule, look up requests and prepare operational changes. TypeScript and Node.js connect the Claude API to SGC tools. Twilio handles WhatsApp and Redis holds conversation and pending-proposal state.

### A schedule change from request to approval

When a clinician becomes unavailable, the scheduling specialist checks the affected agenda and conflicts. The campaigns specialist can prepare a relocation workflow. Staff review the proposed change, and approval is tied to the pending proposal. A trace in the web UI shows delegation and tool calls.

| Specialist | Work in SGC |
| --- | --- |
| Reporting | Retrieves occupancy, room usage and period comparisons from reporting tools. |
| Scheduling | Checks clinician availability, conflicts and individual appointments. |
| Patient operations | Handles administrative records and the request inbox with role-scoped access. |
| Campaigns | Prepares confirmations, waitlist offers, relocation and follow-up workflows. |
| Continuity | Surfaces follow-up orders and prerequisite alerts for reception. |

The separate analytics agent runs read-only reports with the requesting user's authorization. The relocation agent prepares and checks proposals for a clinician's absence. On the patient side, pre-visit intake captures consent and routes warning signs to staff.

### What the routing evaluation measured

Both the single-agent and orchestrated architectures passed 61 of 61 scripted scenarios. The single-agent route exposed 32.85 tool definitions per call on average. Delegation reduced that to 7.62. Strict schema coverage was 14 of 33 tools versus 30 of 33. The audit installs SGC test doubles and uses deterministic model responses. These figures measure routing and tool contracts in that harness.

[Inspect the audit results](evidence.json)

### Walkthrough · From a clinician-absence request to staff approval

[![CintIA multi-agent trace in SGC/CDM](media/cintia-trace-expanded.png)](media/cintia-demo.mp4)

The 22-second silent capture records the actual **CintIA** React interface in **SGC/CDM** using synthetic demonstration data: the orchestrator delegates to **Agenda y horarios** and **Campañas**, streams the reasoning and tool trace, renders the WhatsApp relocation preview, and waits for explicit staff confirmation before queueing any messages. [Play the MP4](https://raw.githubusercontent.com/rubencoto/agentic-portfolio/main/01-multi-agent-assistant/media/cintia-demo.mp4).

| Step | Screenshot |
| --- | --- |
| **1. Workspace & operational radar** — Pending items, autonomy mode (`Pedir confirmación`) and quick actions | ![CintIA workspace home](media/cintia-home.png) |
| **2. Multi-agent delegation trace** — Live reasoning and specialist calls (`Agenda y horarios`, `Campañas`) | ![CintIA multi-agent delegation trace](media/cintia-trace-expanded.png) |
| **3. Human-in-the-loop proposal** — WhatsApp template preview, 3 synthetic cases, and `Pedir ajuste` / `Confirmar y enviar ahora` | ![CintIA relocation proposal card](media/cintia-proposal.png) |
| **4. Post-approval execution** — Queued in local HTTP simulation mode with per-patient status details | ![CintIA approved execution card](media/cintia-executed.png) |

### Audit replay · A cancellation opens a waitlist slot

Scenario C03 is a separate, deterministic test of the waitlist workflow. The table preserves the tool sequence as recorded by the harness.

| Turn | Recorded tool calls | What the result establishes |
| --- | --- | --- |
| 1 | `preparar_oferta_lista_espera` → `delegar_campanas` | The campaigns workflow prepares the waitlist offer. The proposal is ready for review. |
| 2 | `aprobar_y_ejecutar_propuesta` | The harness exercises the approval and execution path. The turn passes. |

Replay these two turns from the repository root with `python showcase.py cintia --scenario C03`. Both turns used test doubles.
