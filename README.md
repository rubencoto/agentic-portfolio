# Agentic systems built for SGC/CDM

I built these systems for **SGC/CDM**, a multispecialty clinical management platform, and its operations assistant, **CintIA**. Each project page follows a concrete workflow and includes evidence from the SGC implementation.

[![CintIA multi-agent delegation trace showing Agenda y horarios and Campañas specialists](01-multi-agent-assistant/media/cintia-trace-expanded.png)](01-multi-agent-assistant/media/cintia-demo.mp4)

In this **SGC/CDM** demonstration, **CintIA** delegates a clinician-absence request across the **Agenda y horarios** and **Campañas** specialists, renders a WhatsApp relocation preview for human approval, and queues the offers only after staff confirm. The UI runs on synthetic demonstration records. [Watch the 22-second walkthrough (MP4)](https://raw.githubusercontent.com/rubencoto/agentic-portfolio/main/01-multi-agent-assistant/media/cintia-demo.mp4).

| System | What I used it for | Evidence |
| --- | --- | --- |
| [CintIA](01-multi-agent-assistant/) | Patient messaging and an operations copilot for clinic staff | Side-by-side execution of the two routing architectures |
| [Recursive self-improvement loop](02-rsi-loop/) | Building, reviewing and evaluating changes to SGC itself | Decisions from an actual engineering cycle |
| [SGC Research Lab](03-evolutionary-research-engine/) | Testing appointment-slot ranking policies before proposing a change to scheduling | Baseline, held-out result and integration proposal |

### Explore the recorded runs

The showcase uses only the Python standard library, so there are no packages to install.

```sh
git clone https://github.com/rubencoto/agentic-portfolio.git
cd agentic-portfolio
python showcase.py cintia
python showcase.py cintia --list-scenarios
python showcase.py cintia --scenario A01
python showcase.py rsi
python showcase.py research
```

The scenario view prints the tool calls and outcome for each recorded turn. The RSI and research views show the original cycle decision and measured pilot results.

### Regenerate evidence from SGC

The production implementation stays in the private SGC repository. Maintainers with an SGC checkout and its Node dependencies installed can regenerate all three evidence files with Python 3.10+:

```sh
python collect_evidence.py /path/to/SGC --output-dir artifacts/evidence
```

The collector runs the real CintIA scripted audit and reads the recorded RSI decision and research proposal. It exports only the fields listed in the collector. The example writes to an ignored directory so you can inspect the exports before replacing the published evidence.
