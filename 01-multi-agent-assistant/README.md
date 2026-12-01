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
