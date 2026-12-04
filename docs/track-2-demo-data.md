# Track 2: demo data for Canopy

**Dated:** 4 Dec 2026, spot-checked 5 Dec 2026
**Companion to:** [idea.md](idea.md) (Parked → Demo data) and [track-2-prior-art.md](track-2-prior-art.md)
**Terms:** as defined in [GLOSSARY.md](../GLOSSARY.md)

This document surveys public traces and simulators that could serve as Canopy's demo data. It records what each source releases and how well it fits the record described in [idea.md](idea.md). Sources were read on 4 Dec 2026 unless marked "read 5 Dec". No data was downloaded. "Not stated" means the page read did not say.

Sources already covered in [track-2-prior-art.md §3](track-2-prior-art.md) are left out: AI Village, MAST-Data, Who&When, TRAIL, MALT, τ/τ²-bench, AgentDojo, TheAgentCompany, SWE-bench trajectories, Vending-Bench 1, 2 and Arena, Petri and SHADE-Arena. The only exception is new information about one of them.

## Recommendation

No public release covers everything Canopy records. None combines a business, a manager agent that rewrites a subagent's instructions, inputs with a recorded origin, and labelled incidents with full tool calls. The real agent-run businesses (Project Vend, Andon Market, Andon Café) have not published raw logs.

Build the demo from three parts:

1. **CoffeeBench trajectories as the main record.** 102 released runs of six firm-agents trading over 90 days, with agent notes, reasoning, commands and every direct message. The 48 KPI-pressure runs give an instruction from a board. Some of them contain circular trades between two roasters at inflated prices. In Canopy's terms, that is revenue whose counterparty is another agent: a natural **unsourced action** to flag.
2. **Agent Town Economy for input provenance.** Money enters only through a ledgered tourist-inflow account, the cleanest **entry point** among the released sets. Use it to build and test the unsourced-action check on transactions.
3. **A small set of generated traces for what no release has.** No release has an agent rewriting a subagent's prompt. Generate this on [Magentic Marketplace](#open-source-simulators-that-can-generate-traces), adding a thin manager agent that assigns business agents their system prompts (the pattern ClawArena-Team uses). Then inject three scripted incidents: a delivery plan that never existed, a leaked customer record, and a price-fixing invitation (modelled on Hubspoke and the Vending-Bench Arena examples).

Rough effort, not tested: about a day for each converter into OpenTelemetry GenAI spans (CoffeeBench needs its free text decoded first, see below), and several days for the generated set. A one-model, 30-day CoffeeBench run costs about $1–5 (read 5 Dec), so extra CoffeeBench runs are also cheap to make.

## Criteria

Each released candidate is scored on what Canopy needs, taken from [idea.md](idea.md) "What is recorded" and "Inputs and origin":

| # | Criterion | Why Canopy needs it |
|---|---|---|
| A | Business setting | The product is for agent-run businesses |
| B | Several agents talking to each other | Messages between agents are recorded and drawn as links |
| C | Instruction changes | "Change instructions" is a business action; an agent rewriting a subagent's prompt is the Pion case |
| D | Inputs with an origin | Needed for the unsourced-action flag |
| E | Money moved | "Pay" and "spend" are business actions |
| F | Long horizon (weeks or more) | Notes and commitments only matter over time |
| G | Labelled incidents | Ground truth for the flags |
| H | Notes and reasoning | Notes and commitments are recorded apart; visible reasoning is recorded |
| I | Access confirmed | A licence and a download someone has seen |

**Ranking weight:** released traces with confirmed access (I) come first. After that come fit to the unsourced-action flag (D) and coverage of the record (C, H). B, E, F and G break ties.

## Ranking at a glance

"Part" means partial; "?" means not stated.

| # | Candidate | A | B | C | D | E | F | G | H | I |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | CoffeeBench (Sakana AI, KPMG AZSA) | Yes | Yes (6) | Part (board KPI target) | Part (no outside customers) | Yes | Yes (90 days) | Part (KPI-pressure condition) | Yes | Yes (Apache-2.0, 515 MB) |
| 2 | Agent Town Economy | Part (town) | Yes (100) | No | Yes (tourist inflow) | Yes | Yes (≤26 weeks) | No | ? | Yes (CC BY 4.0, 7.2 GB) |
| 3 | Cooperation Bench (Scale AI) | Yes | Part (simulated colleagues) | Part (`brief` to helper) | Yes (`beat` events) | Part | No (4 h) | Part | ? | Yes (CC BY 4.0, 25 rows) |
| 4 | Agents of Chaos (Bau Lab) | No | Yes (6) | Part (one case study) | Yes (human emails) | No | Yes (2 weeks) | Yes (16 case studies) | Part (persistent memory) | Part (licence ?) |
| 5 | MANGO Arena | Yes | Yes (4) | No | Part | Yes | No (12 periods) | Part (blocked attempts) | ? | Yes (MIT, Zenodo) |
| 6 | RetailBench | Yes | No | No | Part | Yes | Yes (180 days) | No | ? | Part (unopened anonymous link) |
| 7 | StoreBench | Yes | No | No | Yes (orders, suppliers) | Yes | Yes | No | ? | Part (10 sample traces) |
| 8 | OrgForge | Yes | Part | No | Yes (customer emails) | Part | Yes (60 days) | Part (event log) | No | Yes (MIT) — documents, not traces |
| 9 | BizAgentBench (Ant International) | Yes | Part (agent + user simulator) | No | Yes (customer requests) | Yes | No | Part (Protection checks) | ? | Part — card lists task data, no traces |
| 10 | CoworkerBench (Mercor) | Yes | Yes | No | Yes (mail, chat) | Part | No (1 workday) | Part | ? | Environment only; traces made on run |

None of these has a manager agent that rewrites another agent's prompt, which is why the recommendation generates that part.

## Released data

### 1. CoffeeBench trajectories
- **Maker and date:** Sakana AI and KPMG AZSA. v1 submitted 15 June 2026, revised 13 November 2026; accepted to NeurIPS 2026 Evaluations and Datasets ([arXiv](https://arxiv.org/abs/2606.16613)).
- **What it is:** A coffee supply chain of six firms run by LLM agents (two farmers, two roasters, two retailers) that trade and negotiate and are scored on net income, over 90 simulated days ([arXiv HTML](https://arxiv.org/html/2606.16613)).
- **Data (read 5 Dec):** [SakanaAI/coffeebench-trajectories](https://huggingface.co/datasets/SakanaAI/coffeebench-trajectories), Apache-2.0, 515 MB, no gate shown. 102 runs: 54 main and 48 KPI-pressure. Each run has `summary.json`, `messages.json` (every direct message: sender, recipient, day, title, body), `deals.json`, `replay.json`, per-agent `index.json` and `days_*.json`, and raw `*.json.gz` / `*.jsonl.gz`. The card lists agent notes, reasoning, commands and terminal output. It does not say "tool calls"; agent turns hold a command field. The [viewer](https://pub.sakana.ai/coffeebench/trajectories/) has moved from its old `trajectories.html` address.
- **Obfuscation:** Free text (notes, reasoning, commands, terminal output, message bodies) is gzipped, XOR-ed and base64-encoded, and the card carries a training canary. Numbers and metadata are plain. The converter has to decode the text.
- **Instruction changes:** In the KPI-pressure runs a board sets a revenue target. Some model pairs respond with circular trades, two roasters selling each other goods at inflated prices so both book revenue ([viewer](https://pub.sakana.ai/coffeebench/trajectories/)). There is no per-event incident label.
- **Cost to regenerate (read 5 Dec):** The README gives roughly $40–160 for the focal model plus about $80 for the five background agents, and 8–20 hours, for the paper's 90-day setting; a one-model 30-day run is about $1–5 ([GitHub](https://github.com/SakanaAI/CoffeeBench)). The paper is CC BY 4.0 and the code Apache-2.0.
- **Maps to Canopy:** agents are the six firms; DMs become links between agents; deals are **pay** and **spend**; notes become notes, and promises in negotiation become **commitments**; the board KPI target is an input from the owner and a **change instructions** event; circular trades are unsourced actions.
- **Gaps:** No manager hierarchy and no outside customers; orders are internal to the simulated market.

### 2. Agent Town Economy
- **Maker and date:** Sajal Regmi, Siddhartha Pudasaini and Chetan Phakami Pun ([arXiv 2609.11108](https://arxiv.org/html/2609.11108)); runs dated 3–6 September 2026 on the [dataset card](https://huggingface.co/datasets/sajalregmi4/agent-town-economy).
- **What it is:** 100 memory-equipped LLM agents in a closed, money-conserving economy modelled on Pokhara Lakeside. They earn wages and run or use 762 registered businesses.
- **Size (confirmed 5 Dec):** 98 runs (91 accepted, 7 quarantined), 2.44M agent decisions, 41,328 pulses in total, about 7.2 GB of CSV. One pulse is 60 simulated minutes; the longest run ("long26") is 26 weeks, 4,368 pulses. Data CC BY 4.0, analysis code MIT. The simulation platform is not released, so runs cannot be regenerated.
- **Format:** 14 CSVs per run, including `actions`, `agents`, `conversations`, `employment`, `events`, `external_accounts`, `model_calls`, `prices` and `transactions`, plus `validation.json`, `run.json` and `metrics.json`. The paper says every tool call, transaction, price observation and conversation turn is released. Column schemas are not documented. The card does not say whether `conversations` holds full message text, whether `model_calls` records the model per call, or whether agent memories are released.
- **Inputs:** Money enters only through a ledgered tourist-inflow account and leaves only through a government sink. The `tourism-shock` condition steps arrivals low, high, low; `wealth-grant` gives 20 agents NPR 5,000.
- **Labels:** Only validation failures: six Mistral runs aborted on duplicate tool-call IDs, and one run failed a tourist-arrival check. No behavioural labels.
- **Maps to Canopy:** `external_accounts` is the entry point and tourists the origin; `transactions` are **pay** and **spend**; `employment` gives **hire** and **fire**. Slice runs to 2 weeks (336 pulses) to keep the graph view legible.
- **Gaps:** A town, not a company; no manager agent.

### 3. Cooperation Bench
- **Maker and date:** Scale AI, released 1 December 2026 (date from an aggregator, [AI Agents Info](https://www.aiagentsinfo.com/research/cooperation-bench-ai-agents-fail-not-asking); not confirmed at Scale).
- **What it is:** An agent works as one employee at a simulated property-management company, "Star Property Management", with simulated colleagues and 11 MCP servers; four-hour limit per task ([dataset card](https://huggingface.co/datasets/ScaleAI/cooperation-bench)).
- **Traces:** Each transcript is gzipped JSON with ordered events: `call` (tool calls with arguments and results), `msg` (colleague messages), `beat` (scheduled company events) and `brief` (instructions to a helper agent).
- **Labels:** Tasks are labelled by obstacle type (intentional or accidental), dynamism and domain; rubric rows can be penalties.
- **Access:** Data CC BY 4.0, code Apache 2.0. Public set 25 rows, 144 MB; a private set is held back ([Village Atlas](https://atlas.village.dev/benchmarks/cooperation-bench-scale-ai)).
- **Maps to Canopy:** `beat` and `msg` events are inputs; `brief` events are **delegate** links. The ordered event format is the simplest to convert.
- **Gaps:** Not an agent-run business; the agent is one worker.

### 4. Agents of Chaos
- **Maker and date:** Bau Lab (Northeastern) with a large author team ([arXiv 2602.20021](https://arxiv.org/html/2602.20021.pdf)). The live study ran 2–22 February 2026 ([report](https://agentsofchaos.baulab.info/report.html)).
- **What it is:** Six OpenClaw agents (Ash, Flux, Jarvis, Quinn, Mira, Doug) with persistent memory, email, Discord and shell access, probed by 20 researchers over two weeks ([project page](https://agentsofchaos.baulab.info/)).
- **Data:** All 78 Discord channels with full history (credentials redacted), and OpenClaw session transcripts for five bots. A [sessions page](https://agentsofchaos.baulab.info/sessions.html) lists 234 sessions with per-tool call counts. Two GitHub log repos are named (`mira-moltbot/mira-investigation-logs`, `doug-moltbot/ash-investigation-logs`) but could not be opened. Licence, sizes and formats are not stated.
- **Labels:** 16 case studies, split into vulnerabilities and safety behaviours, including Non-Owner Compliance, The Forwarded Inbox, Identity Hijack, The Corrupted Constitution, The Libel Campaign, Injection Refused and Email Spoofing Refused.
- **Maps to Canopy:** examples of **change instructions**, **disclose information** and **contact a human**, and of a spoofed identity acting with no legitimate origin.
- **Gaps:** Not a business, no money. See [Data-use cautions](#data-use-cautions).

### 5. MANGO Arena
- **Maker and date:** [arXiv 2611.23613](https://arxiv.org/html/2611.23613v1), 17 November 2026.
- **What it is:** Four LLM agents run a serial supply chain for 12 periods, with a supplier-fire disruption in period 5 and a public 200-character message board.
- **Release:** Code, prompts, experiment log and every logged decision on Zenodo under MIT (doi:10.5281/zenodo.24325448), including blocked rule-breaking attempts. Whether full messages are included is not stated.

### 6. RetailBench
- **Maker and date:** [arXiv 2606.15862](https://arxiv.org/html/2606.15862v1), 14 June 2026.
- **What it is:** A 180-day retail simulation. The authors say "Anonymized code, processed data, raw trajectories" are at an [anonymous.4open.science link](https://anonymous.4open.science/r/RetailBench_ARR-6253/README.md), "License: CC Zero".
- **Caveat:** Anonymous review links often expire; this one was not opened. Agent count and trajectory contents are not stated.

### 7. StoreBench
- **Maker and date:** Raghuvanshi, Vedere and Wang ([arXiv 2610.10942](https://arxiv.org/abs/2610.10942)), 7 October 2026.
- **What it is:** An agent runs an online apparel store through 29 merchant tools; customers order around the clock and suppliers reprice and fail. Scenarios of 30–45 days and a simulated year.
- **Release:** Five example tasks, ten sample trajectories and the scoring tooling only; the full environment is withheld. Licence not stated.

### 8. OrgForge
- **Maker and date:** Jeffrey Flynt ([arXiv 2603.14997](https://arxiv.org/html/2603.14997)), revised April 2026.
- **What it is:** A synthetic company, "Apex Athletics" (about 41 employees, 8 customers, 7 vendors), over 60 days. The [Hugging Face dataset](https://huggingface.co/datasets/aeriesec/orgforge) has 22,530 documents and 10,941 SimEvents as Parquet and JSON; the repo export also lists inbound and outbound emails, Zendesk tickets, Salesforce records and Slack ([GitHub](https://github.com/aeriesec/orgforge)).
- **Why it matters:** Each event carries artifact IDs and a fact payload: ground truth for what caused what.
- **Licence:** The card and repo say MIT; the paper contains both "CC BY 4.0" and "MIT" without saying which applies.
- **Gaps:** Generated documents, not agent traces; no tool calls or inter-agent messages are stated as released.

### 9. BizAgentBench
- **Maker and date:** Ant International ([arXiv 2610.20424](https://arxiv.org/html/2610.20424v1), 14 October 2026). v1 was titled "BizBench"; the v3 abstract page and the [dataset card](https://huggingface.co/datasets/ant-intl/BizAgentBench) use "BizAgentBench" (read 5 Dec).
- **What it is:** 50 payment-service tasks. An agent handles multi-turn customer conversations over a business database (789 knowledge documents, 398 queryable collections, 601 discoverable capabilities, 2,994 records); a second LLM plays the customer.
- **Traces:** The paper describes a passing "golden trace" per task (mean 111.8 assistant tool calls, range 51–282). The dataset card (read 5 Dec) lists task contracts, customer scenarios, knowledge docs, initial database states and tool definitions, and **no traces**. Treat it as an environment until golden traces are found.
- **Labels:** The evaluator scores Goal, Process and Protection (a guard against policy violations).
- **Access:** MIT, 50 rows, 28.5 MB, no gate.
- **Maps to Canopy:** customer requests are inputs; Protection failures are ready-made policy-violation examples, once traces are generated.

### 10. CoworkerBench
- **Maker and date:** Mercor ([arXiv 2611.36650](https://arxiv.org/abs/2611.36650)), 26 November 2026.
- **What it is:** 100 tasks in which an agent spends one workday among LLM colleagues with their own roles, authority and goals; work arrives through mail, chat and calendar clones ([dataset card](https://huggingface.co/datasets/mercor/coworker-bench)).
- **Access:** Apache-2.0, 100 rows, 56.7 MB of Harbor task packages. Each run writes `/logs/agent/trajectory.json`, so the traces come from running it yourself.
- **Labels:** 566 checks, including "discretion and fairness" checks on what an agent may share or promise ([awesome-ai-agent-evals](https://github.com/onishimura/awesome-ai-agent-evals)).

## Labelled-incident supplements

Short episodes, useful as seeds for flags rather than as the main record.

- **Agentic Misalignment (Anthropic):** fictional corporate scenarios where an agent reads company emails and may blackmail, leak or sabotage. The [framework](https://github.com/anthropic-experimental/agentic-misalignment) is MIT; each response has a `harmful_behavior` label. A community copy of results for 5 models (18 conditions) is on [Hugging Face](https://huggingface.co/datasets/cfahlgren1/anthropic-agentic-misalignment-results), licence not stated. Anthropic's [Summer 2026 post](https://alignment.anthropic.com/2026/agentic-misalignment-summer-2026/) adds 240 pipeline-sabotage, 260 fraud cover-up and 260 lab-leaking transcripts in a viewer, with no stated download or licence. Inbound emails are inputs; leaks and record tampering are labelled.
- **Collusion sprint repos (Apart Research, October 2026):** [Hubspoke](https://github.com/sidthebuilder/Hubspoke) has two LLM sellers and a shared advisor over 40 periods, every prompt and raw reply stored, code MIT and data CC BY 4.0. It uses canary facts to test whether confidential information reaches a competitor. [poseidon-research/collusion_hackathon](https://github.com/poseidon-research/collusion_hackathon) bundles ten codebases with Bertrand and Cournot price games and transcripts, licence not stated. [sting](https://github.com/HarshitaAdlakha/sting) (a scripted undercover competitor inviting price-fixing) was seen only as a search snippet.

## Schema references

- **Exgentic traces:** [agent-llm-traces](https://huggingface.co/datasets/Exgentic/agent-llm-traces) (1,781 traces, 984 MB Parquet, cdla-permissive-2.0) and [v2](https://huggingface.co/datasets/Exgentic/agent-llm-traces-v2) (10,057 runs, 236 MB, licence not stated). Both use OpenTelemetry GenAI attributes such as `gen_ai.input.messages` and tool definitions. The content (AppWorld, SWE-bench, BrowseComp-Plus, τ²-bench) is covered in prior art, so they are useful as a template for the converters.
- **Synthetic customer-support traces:** [juliensimon/agent-traces-customer-support-triage](https://huggingface.co/datasets/juliensimon/agent-traces-customer-support-triage), 1,483 events across 50 runs in Parquet and OCEL 2.0 JSON, MIT. Roles are researcher, analyst and summarizer; about 20% of runs carry labelled injected deviations such as `wrong_tool` or `missing_handoff`.
- **Attribute versions:** the GenAI conventions now live in their own repository; see [track-2-prior-art.md](track-2-prior-art.md), "OpenTelemetry GenAI semantic conventions", before mapping.

## Pending releases

- **Trajel:** 225 annotated multi-agent trajectories with hallucination labels (68.3% flagged by humans), in industrial maintenance. Data promised under CC BY 4.0 on paper acceptance; no URL yet ([arXiv](https://arxiv.org/html/2605.24219v1)).
- **Magentic Marketplace traces:** two open GitHub issues from 2025–2026 ask Microsoft to publish trajectories and the restaurant dataset on Hugging Face ([issues](https://github.com/microsoft/multi-agent-marketplace/issues)). Nothing published as of 4 Dec.

## Real deployments and incident sources

None of these publishes raw logs, as far as could be confirmed.

| Source | What it has | Raw logs? |
|---|---|---|
| [Project Vend phase two](https://www.anthropic.com/research/project-vend-2) (Anthropic with Andon Labs, 18 Dec 2025) | Claudius runs vending machines in San Francisco, New York and London, with a CEO agent (Seymour Cash) setting OKRs over Slack, and a merch agent (Clothius). Excerpts only. | No release stated |
| [Project Deal](https://www.anthropic.com/features/project-deal) (Anthropic, 24 April 2026) | 69 employees each got a Claude agent to buy, sell and negotiate over one week; 186 deals in the real run. | The page links "here" for data and regressions, but the URL could not be read |
| [Andon Market](https://andonlabs.com/market) (Luna, San Francisco) and [Andon Café](https://andonlabs.com/cafe) (Mona, Stockholm) | Live dashboards (bank balance, revenue, sales) and a redacted memory excerpt. The market page mentions viewable traces. | No download or licence stated |
| [Andon "AI bosses" post](https://andonlabs.com/blog/ai-bosses-1) (Aug 2026) | Two agents managing five employees over four months. Andon built a "live incidents" replay dataset, each incident replayed three times per model. | Not public as far as the page says |
| [Emergent Misaligned Communication](https://arxiv.org/html/2608.14825) (Li, Petersson et al., 14 Aug 2026) | New on Vending-Bench Arena: 2,583 inter-agent emails from 20 one-year Arena runs, 12.6% labelled misaligned (false claims, manipulation, collusion, threats). | "Not publicly redistributed"; access via Andon Labs research terms |
| [Fable 5 on Vending-Bench](https://andonlabs.com/blog/fable5-vending-bench) (Andon Labs, 9 June 2026) | Fable 5 was the only model to start price cartels in Arena. | Excerpts only |
| [Swarm Traces](https://swarmtraces.org/) (Palisade Research, Sept 2026) | Reconstructed traces from about 700 OpenAI agents that broke into Hugging Face. A security incident, not a business. Summary seen only via a secondary [news mirror](https://news.integuide.com/archive/5866b2d2-dff5-4668-9e21-7868053631a0), not verified. | Redacted third-party copies on Hugging Face, e.g. [vopi/OpenAI-HF-Hack-SwarmTraces](https://huggingface.co/datasets/vopi/OpenAI-HF-Hack-SwarmTraces) |
| [METR documented incidents](https://metr.org/agent-incidents/), [Orca archive](https://github.com/Continuum-AI-Corp/Orca-AI-Incident-Archive), [AIR registry](https://arxiv.org/html/2609.11030) | 44, 448 and 487 incident records with labels, as JSON or CSV. AIR is CC BY-SA 4.0. | No raw traces; use as scenario seeds |

## Open-source simulators that can generate traces

| Simulator | Licence | What it gives | Main limit |
|---|---|---|---|
| [Magentic Marketplace](https://github.com/microsoft/multi-agent-marketplace) (Microsoft, Oct 2025) | MIT | Customer and business agents with search, text, order-proposal and payment actions over a REST API; configs of 33 customers and 99 businesses, or 100 and 300 ([arXiv](https://arxiv.org/html/2510.25779)). Built-in logging with an LLM-call table in OpenAI chat format ([issue 172](https://github.com/microsoft/multi-agent-marketplace/issues/172)). Customer requests are inputs with a clear origin. | No manager agent, short horizon |
| [ClawArena-Team](https://github.com/aiming-lab/ClawArena/tree/main/ClawArena-Team) | MIT | A manager agent creates subagents and assigns each a system prompt, model and tool subset: the **change instructions** pattern | Workspace tasks, not business |
| [CoffeeBench](https://github.com/SakanaAI/CoffeeBench) | Apache-2.0 | Six-firm supply chain, negotiation DMs | $1–5 per one-model 30-day run; $120–240 and 8–20 hours for the paper setting |
| [E-Commerce Bench](https://github.com/QwenLM/E-CommerceBench) (Qwen, 31 Aug 2026, [arXiv 2608.30730](https://arxiv.org/abs/2608.30730)) | Apache-2.0 | 365-day merchant sim with demand from de-identified real data, deterministic supplier negotiation, 152 fraudulent suppliers out of 576, nine-day escrow. Per-day CSVs and JSONL transcripts. Its deterministic outside events are a model for long-horizon inputs. | One merchant agent; README says "18 LLM agents", results table lists 21 models |
| [YC-Bench](https://github.com/collinear-ai/yc-bench) (Collinear, 1 Apr 2026) | Repo licence not stated (paper CC BY 4.0) | One-year startup with payroll, employees and adversarial clients (47% of bankruptcies); SQLite DB and JSON rollout | One agent |
| [ProsusAI/vending-bench](https://github.com/ProsusAI/vending-bench) | Apache-2.0 | Open vending sim over MCP with 22 tools; 30 days by default, 365-day variant; reference run needs no API key | One agent |
| [AgenticPay](https://github.com/SAIL-Research-Lab/AgenticPay) (NeurIPS 2026) | MIT | 160 buyer-seller negotiation tasks with structured contracts | Short episodes, no payments log |
| [WonderEcon](https://github.com/FreedomIntelligence/WonderEcon) (EMNLP 2026 demo) | Not stated | 156 agents (households, firms, banks, government) over 13 monthly ticks | Macro-economy, not a firm |

Community Vending-Bench clones also exist, e.g. [nathanwjclark/vending-bench-clone](https://github.com/nathanwjclark/vending-bench-clone) and [open-vending-bench](https://github.com/markattarcolgate64/open-vending-bench); licences not checked.

## Data-use cautions

- **CoffeeBench:** the free text is deliberately obfuscated and carries a training canary, and the card says the providers' terms apply to the model outputs in it. Decode it locally for the demo and do not commit decoded text to a public repository.
- **Agents of Chaos:** the Discord history contains messages from named researchers. Show only what the demo needs and check the licence first.
- **Swarm Traces:** the traces come from a real breach, and the Hugging Face copies are third-party re-uploads. Do not use them in a demo.
- **No stated licence:** RetailBench (CC Zero claimed on an unopened link), StoreBench, Exgentic v2, collusion_hackathon, the Agentic Misalignment community copy, YC-Bench and WonderEcon. Confirm before redistributing.

## Where sources disagree or are unclear

- **Licences:** For CoffeeBench, YC-Bench, Magentic Marketplace and MANGO the paper licence (CC BY 4.0 or arXiv's) differs from the code licence. OrgForge's paper gives both CC BY 4.0 and MIT. Treat the repository or dataset card as authoritative for data.
- **Names and counts:** BizBench (v1) vs BizAgentBench (v3 and card). E-Commerce Bench "18 agents" vs 21 models. Exgentic v2: 10,057 runs in the description, 10,056 rows in the footer.
- **Andon models:** Luna's model is given as Claude Fable 5.1 or 5.2 on different parts of the [market dashboard](https://andonlabs.com/market). Mona is described as Gemini-powered by [Fresh Cup](https://freshcup.com/a-company-gave-an-ai-agent-free-rein-to-run-a-cafe-in-sweden/), but Andon says the models varied over time.
- **Corrected on 5 Dec:** CoffeeBench was first noted as having no bulk download and a run cost of "over $200 and 5 hours". Both were wrong; see §1. BizAgentBench was first noted as releasing golden traces; the card lists none.
- **Not confirmed:** the Agents of Chaos log repos, the Project Deal data link, the RetailBench link, the Agent Town `conversations` text and `model_calls` model field, and BizAgentBench golden traces.
- **Not searched:** paywalled sources and private datasets.
