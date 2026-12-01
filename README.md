# Agentic systems built for SGC/CDM

I built these systems at **TuCitaOnline** for **SGC/CDM**, a multispecialty clinical management platform, and its operations assistant, **CintIA**. Each project page follows a concrete workflow and includes evidence from the SGC implementation.

[![CintIA displays a recurring schedule proposal and the staff approval button](01-multi-agent-assistant/media/schedule-proposal.png)](01-multi-agent-assistant/media/cintia-scheduling.mp4)

In this **SGC/CDM** demonstration for **TuCitaOnline**, **CintIA** presents a recurring schedule change so reception can request an adjustment or approve it. The screen uses demo records. [Watch the 24-second clip](https://raw.githubusercontent.com/rubencoto/agentic-portfolio/main/01-multi-agent-assistant/media/cintia-scheduling.mp4).

| System | What I used it for | Evidence |
| --- | --- | --- |
| [CintIA](01-multi-agent-assistant/) | Patient messaging and an operations copilot for clinic staff | Side-by-side execution of the two routing architectures |
| [Recursive self-improvement loop](02-rsi-loop/) | Building, reviewing and evaluating changes to SGC itself | Decisions from an actual engineering cycle |
| [SGC Research Lab](03-evolutionary-research-engine/) | Testing appointment-slot ranking policies before proposing a change to scheduling | Baseline, held-out result and integration proposal |

### Explore the recorded runs

From a clone of this repository, run:

```sh
python showcase.py cintia
python showcase.py cintia --scenario A01
python showcase.py rsi
python showcase.py research
```

The scenario view prints the tool calls and outcome for each recorded turn. The RSI and research views show the original cycle decision and measured pilot results. The production implementation stays in the private SGC repository. Maintainers with an SGC checkout and its Node dependencies installed can regenerate all three evidence files with Python 3.10+:

```sh
python collect_evidence.py /path/to/SGC
```

The collector runs the real CintIA scripted audit and reads the recorded RSI decision and research proposal. It exports only the fields listed in the collector.
