# Track 2: prior art for trace-based oversight

**Notes dated:** 4 Dec 2026
**Companion to:** [track-2-research-notes.md](track-2-research-notes.md) and [track-2-the-autonomous-company.md](track-2-the-autonomous-company.md)

These notes record what already exists for the idea under discussion: ingest traces from agents running a business, map each event to an ontology of agent actions and interactions, build a knowledge graph, and use the graph to analyse agent–agent, agent–system and agent–human interaction. This file records facts only. Every source was read on 4 Dec 2026 (written "read 4 Dec" below). Where a page and a repository disagree, both are given.

## 1. Tools that analyse or monitor agent traces

### Summary table

| Tool | Maker | What it does | Graph or ontology? | Open source? |
|---|---|---|---|---|
| Docent | Transluce | Agent behaviour analysis: ingests runs, a query language (DQL), labels, rubrics/judges, clustering | No graph or ontology described | Yes, Apache-2.0, self-host guide |
| Inspect Scout | Meridian Labs with UK AISI | Scanners (LLM, grep, custom) over thousands of transcripts | Tree of spans ("timelines"), not a graph | Yes, MIT |
| Inspect log viewer | UK AISI | Logs and views every message and event of an Inspect eval | No | Yes, MIT |
| LangSmith Insights | LangChain | Clusters traces/threads into categories and subcategories | Two-level taxonomy plus attributes; no graph | No licence stated; self-hosted edition exists |
| Langfuse | Langfuse (copyright ClickHouse, Inc.) | OTel-based tracing, evals; "agent graphs" view | Agent graph (DAG) inferred from observation nesting and timing | MIT outside `ee/` folders |
| Arize Phoenix / Arize AX | Arize | Tracing, evals, sessions; agent trajectory graph | Graph from `graph.node.id` / `graph.node.parent_id` span attributes | Phoenix: Elastic License 2.0 |
| AgentOps | AgentOps | Session waterfall of LLM calls, actions, tools, errors | No graph view described | App open source; SDK MIT |
| W&B Weave | Weights & Biases | Tracing and evaluation toolkit | Not checked | Apache-2.0 |
| Invariant Guardrails / Explorer | Invariant Labs | Rule language over traces, including flows between tool calls; trace viewer | Rules match ordered flows `(a) -> (b)` between trace events | Apache-2.0 |
| Clio (now "Anthropic Insights") | Anthropic | Facet extraction and hierarchical clustering of conversations, privacy-preserving | Multi-level cluster hierarchy | Not stated as open source |
| Andon Labs guardrail (Pion) | Andon Labs | Compares agent behaviour to its system prompt and warns on rule breaks | Not described | Not stated; no public release found |

### Docent (Transluce)

- Described as a platform that "analyzes your traces and explains what failure modes or environment issues are driving" eval results; uses include scaffold iteration, comparing checkpoints, and catching reward hacking and broken environments ([docs.transluce.org](https://docs.transluce.org/), read 4 Dec).
- Docs list ingestion via SDK, tracing, an agentic `/docent` plugin, and integrations for Inspect, Harbor (ATIF) and NeMo Gym. Data model: Collection, Agent Run, Transcript, Metadata, Chat Messages. Analysis via "DQL" structured queries, labels, rubrics/judges and clustering (the last three now under "Legacy") ([docs index](https://docs.transluce.org/llms.txt), read 4 Dec). No graph or ontology feature is listed.
- Repo [TransluceAI/docent](https://github.com/TransluceAI/docent) is Apache-2.0 (LICENSE: "Copyright 2025 Clarity AI Research Inc., dba Transluce"), created 13 Aug 2025, and links a self-host guide (read 4 Dec via GitHub API).

### Inspect, Inspect log viewer and Inspect Scout (UK AISI, Meridian Labs)

- Inspect logs are JSON in `.eval` (binary, default since v0.3.46) or `.json` files. Each sample stores `messages` and `events` (the transcript), model-call request IDs and usage; `read_eval_log`, `read_eval_log_samples` and `inspect log dump` read them ([Inspect eval logs](https://inspect.aisi.org.uk/eval-logs.html), read 4 Dec). Repo [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) is MIT.
- Inspect Scout is "an open-source tool for systematic, quantitative transcript analysis" built on Inspect, which "can be scaled to analyse thousands of transcripts in parallel". Built-in scanners include refusal, evaluation-awareness and command-error detection. AISI's paper sets out a seven-step pipeline (define purpose, build database, inspect manually, refine into signals, design scanner, validate against ground truth, act on results) ([AISI blog, 25 Feb 2026](https://www.aisi.gov.uk/blog/a-pipeline-for-transcript-analysis-using-inspect-scout), read 4 Dec).
- Multi-agent: Scout models a transcript as "timelines": a tree of `TimelineSpan`s (agent, tool or scorer) holding events and child spans, with `branches` recording discarded retries. Scanners can scan each span separately (`timeline=True`) ([Scout multi-agent docs](https://meridianlabs-ai.github.io/inspect_scout/multi_agent.html), read 4 Dec).
- Import sources: Inspect logs, Arize Phoenix, LangSmith, Logfire, MLflow, W&B Weave, Claude Code local session files (`~/.claude/projects/`), Harbor ATIF, or custom data. Storage is Parquet ([Scout importing docs](https://meridianlabs-ai.github.io/inspect_scout/db_importing.html), read 4 Dec). Repo [meridianlabs-ai/inspect_scout](https://github.com/meridianlabs-ai/inspect_scout) is MIT.

### LangSmith Insights (LangChain)

- Insights "sorts your agent's traces into categories and subcategories". It summarises a sample (default up to 500 traces from the last 7 days), builds up to 10 top-level categories, then assigns new conversations (threads or traces) to one category and subcategory, plus per-trace attributes ([LangSmith Insights docs](https://docs.langchain.com/langsmith/insights), read 4 Dec).
- On Plus and Enterprise plans. Self-hosted continuous Insights needs "v0.18 or later with SmithDB" (same source). No licence is stated for the platform. The old SDK repo `langchain-ai/langsmith-sdk` (MIT) was archived 16 Oct 2026 (GitHub API, read 4 Dec).

### Langfuse

- Agent graphs "provide a visual representation of complex AI agent workflows", with Aggregated and Expanded views. A trace is treated as agentic if it has an observation of any type other than `span`, `event` or `generation`. The graph is "inferred automatically from the observations' timings and nesting", or comes from the LangGraph integration ([Langfuse agent graphs](https://langfuse.com/docs/observability/features/agent-graphs), read 4 Dec).
- Repo [langfuse/langfuse](https://github.com/langfuse/langfuse): MIT for content outside `ee/` directories. The LICENSE reads "Copyright (c) 2023-2026 ClickHouse, Inc." The repo describes itself as "built on OpenTelemetry" (GitHub API, read 4 Dec).

### Arize Phoenix / Arize AX

- "Agent Trajectory" "visualizes the execution as an interactive graph and path diagram": which agents call which, loops, and failing paths. Nodes come from the span attribute `graph.node.id`, with `graph.node.parent_id` recommended. If the parent is missing, it is inferred from the span hierarchy ([Arize AX agent graphs](https://arize.com/docs/ax/observe/tracing-concepts/agent-graphs), read 4 Dec). The page presents this as an AX feature. It does not say whether open-source Phoenix has it.
- Phoenix LICENSE is the Elastic License 2.0, which forbids offering it "as a hosted or managed service" ([Arize-ai/phoenix](https://github.com/Arize-ai/phoenix), read 4 Dec).

### AgentOps

- Records each program run as a session and shows a "Session Waterfall" of "LLM calls, Action events, Tool calls, and Errors". "The AgentOps app is open source" ([AgentOps docs](https://docs.agentops.ai/v2/introduction), read 4 Dec). The SDK repo [AgentOps-AI/agentops](https://github.com/AgentOps-AI/agentops) is MIT. No graph view is described.

### W&B Weave

- Repo [wandb/weave](https://github.com/wandb/weave) is Apache-2.0, "a toolkit for developing AI-powered applications". The docs URL now redirects to `docs.coreweave.com/weave/` (read 4 Dec). Feature details were not read (see "Couldn't verify").

### Invariant Guardrails and Explorer (Invariant Labs)

- Guardrails is "a comprehensive rule-based guardrailing layer" deployed as an MCP or LLM proxy. Its rules match flows between trace events, for example `(call: ToolCall) -> (call2: ToolCall)` where `call is tool:get_inbox` and `call2 is tool:send_email(...)`. Rules can also be run with `LocalPolicy.analyze(messages)` over a stored trace ([invariantlabs-ai/invariant README](https://github.com/invariantlabs-ai/invariant), Apache-2.0, read 4 Dec).
- [invariantlabs-ai/explorer](https://github.com/invariantlabs-ai/explorer) (Apache-2.0) is "A better way of testing, inspecting, and analyzing AI Agent traces". Both repos were last pushed 12 Jan 2026 (GitHub API, read 4 Dec).

### Clio (Anthropic)

- Clio extracts per-conversation "facets" (topic, turns, language), clusters similar conversations, has Claude title and summarise each cluster, and arranges clusters in a multi-level hierarchy. "Only the higher-level clusters are visible to human analysts", and clusters need a minimum number of unique users. Published 12 Dec 2024; the tool is now called "Anthropic Insights". The page does not say it is open source ([Anthropic, Clio](https://www.anthropic.com/research/clio), read 4 Dec).

### Andon Labs

- Andon describes "a guardrail system that continuously compares Luna's behavior to the system prompt" and "sends warnings when rules are broken". The page also shows "traces" of Luna's operations ([andonlabs.com/market](https://andonlabs.com/market), read 4 Dec). No public or open-source release of this monitor was found (web search, 4 Dec).

### Other tools found (not examined in depth)

Open-source OTel-based LLM/agent observability projects, with licences per GitHub API (read 4 Dec): [Laminar](https://github.com/lmnr-ai/lmnr) (Apache-2.0), [Opik](https://github.com/comet-ml/opik) (Apache-2.0), [OpenLLMetry](https://github.com/traceloop/openllmetry) (Apache-2.0), [OpenLIT](https://github.com/openlit/openlit) (Apache-2.0), [Agenta](https://github.com/Agenta-AI/agenta) (MIT outside `ee/`).

## 2. Schemas, ontologies and taxonomies

### OpenTelemetry GenAI semantic conventions

- The GenAI conventions moved out of the main semconv repo into [open-telemetry/semantic-conventions-genai](https://github.com/open-telemetry/semantic-conventions-genai) (Apache-2.0, created 5 May 2026). The old opentelemetry.io pages now say they are "no longer maintained" there ([opentelemetry.io GenAI page](https://opentelemetry.io/docs/specs/semconv/gen-ai/), read 4 Dec).
- Status of the whole GenAI set: **Development** ([docs/gen-ai/README.md](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/README.md), read 4 Dec).
- Agent spans ([gen-ai-agent-spans.md](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md), read 4 Dec):
  - **Create agent** (`gen_ai.operation.name = create_agent`).
  - **Invoke agent**, client (remote) or internal (in-process). Internal spans use `invoke_agent` "when an LLM drives the control flow through tool calls", `invoke_workflow` "when the application defines the control flow" (for example LangGraph `StateGraph`, CrewAI `Crew`), or `invoke_{framework_entrypoint}`.
  - **Plan** (`plan`): "an agent planning or task decomposition phase".
  - Attributes on these spans include `gen_ai.agent.id`, `gen_ai.agent.name`, `gen_ai.agent.version`, `gen_ai.agent.description`, `gen_ai.conversation.id`, `gen_ai.provider.name`, `gen_ai.request.model` and token usage.
  - `gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.system_instructions` and `gen_ai.tool.definitions` are **Opt-In**.
- Tool spans: `gen_ai.execute_tool`, with `gen_ai.tool.type` values such as `function`, `extension` and `datastore`. There are specialised spans for "Agent as a tool", Agent Skills (load skill, read skill resource) and command execution ([execute-tool.md](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/execute-tool.md), read 4 Dec).
- Separate conventions exist for the **Agent2Agent (A2A)** protocol (task lifecycle, `contextId` correlation) and for **MCP**, both in Development ([a2a.md](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/a2a.md), read 4 Dec).
- The output message schema has a `reasoning` part type and provider-specific parts such as `anthropic.redacted_thinking` ([test case](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/non-normative/tests/cases/output-messages-reasoning-and-generic-parts.yaml), read 4 Dec).
- OpenAI Agents SDK tracing has its own span types: agent, generation, function, guardrail, handoff, plus task, turn, transcription and speech ([OpenAI Agents SDK tracing](https://openai.github.io/openai-agents-python/tracing/), read 4 Dec).

### Agent Trajectory Interchange Format (ATIF, Harbor)

- "The Agent Trajectory Interchange Format (ATIF) records an agent's complete interaction history as JSON." The current version is ATIF-v1.8. Top-level fields are `agent`, `steps`, `session_id`, `trajectory_id`, `final_metrics`, `subagent_trajectories` and `extra`. Each step has `source` (user, agent or system), `tool_calls`, `observation` and `metrics`. Embedded subagents were added in v1.7 ([Harbor ATIF docs](https://docs.harborframework.com/agents/atif), read 4 Dec). Docent, Inspect Scout and Phoenix all import ATIF (sources in section 1; Phoenix per its [April 2026 release note](https://arize.com/docs/phoenix/release-notes/04-2026/04-03-2026-atif-trajectory-upload.md), seen in search results 4 Dec).

### OWASP

- **Top 10 for Agentic Applications 2026**, published 9 Dec 2025 ([OWASP page](https://genai.owasp.org/top-10-for-agentic-applications-2026/), read 4 Dec):
  - ASI01 Agent Goal Hijack
  - ASI02 Tool Misuse and Exploitation
  - ASI03 Identity and Privilege Abuse
  - ASI04 Agentic Supply Chain Vulnerabilities
  - ASI05 Unexpected Code Execution (RCE)
  - ASI06 Memory & Context Poisoning
  - ASI07 Insecure Inter-Agent Communication
  - ASI08 Cascading Failures
  - ASI09 Human-Agent Trust Exploitation
  - ASI10 Rogue Agents

  Site content is CC BY-SA 4.0.
- **Agentic AI – Threats and Mitigations**: v1.0 is dated 17 Feb 2025 ([OWASP resource page](https://genai.owasp.org/resource/agentic-ai-threats-and-mitigations/)). The downloadable PDF is **v1.1, December 2025**, licensed CC BY-SA 4.0, with threats T1–T17 ([PDF](https://genai.owasp.org/download/45674/), both read 4 Dec):
  - T1 Memory Poisoning
  - T2 Tool Misuse
  - T3 Privilege Compromise
  - T4 Resource Overload
  - T5 Cascading Hallucination Attacks
  - T6 Intent Breaking & Goal Manipulation
  - T7 Misaligned & Deceptive Behaviors
  - T8 Repudiation & Untraceability
  - T9 Identity Spoofing & Impersonation
  - T10 Overwhelming Human in the Loop
  - T11 Unexpected RCE and Code Attacks
  - T12 Agent Communication Poisoning
  - T13 Rogue Agents in Multi-Agent Systems
  - T14 Human Attacks on Multi-Agent Systems
  - T15 Human Manipulation
  - T16 Insecure Inter-Agent Protocol Abuse
  - T17 Supply Chain Compromise

  T8 is defined as actions that "cannot be traced back or accounted for due to insufficient logging or transparency". Its listed mitigations include "comprehensive logging, cryptographic verification, enriched metadata, and real-time monitoring".

### MITRE ATLAS

- Data release v2026.11 (27 Nov 2026) "contains 1 matrix, 16 tactics, 137 techniques, 98 sub-techniques, 44 mitigations, 85 case studies, 50 entities, and 39 software records". The authoritative data is YAML, with tooling to generate STIX 2.1, Navigator layers and Excel; licence Apache-2.0 ([mitre-atlas/atlas-data CHANGELOG and README](https://github.com/mitre-atlas/atlas-data), read 4 Dec).
- Agent-specific entries in `dist/v6/ATLAS-2026.11.yaml` (read 4 Dec):
  - Techniques:
    - AML.T0053 AI Agent Tool Invocation
    - AML.T0080 AI Agent Context Poisoning
    - AML.T0081 Modify AI Agent Configuration
    - AML.T0086 Exfiltration via AI Agent Tool Invocation
    - AML.T0101 Data Destruction via AI Agent Tool Invocation
    - AML.T0118 Autonomous AI Agent Communication (with .001 Direct Agent Communication)
    - AML.T0130 AI Agent Response Biasing
    - AML.T0034.002 Agentic Resource Consumption
  - Mitigations:
    - AML.M0029 Human In-the-Loop for AI Agent Actions
    - AML.M0038 AI Agent Scope Drift Detection
    - AML.M0037 AI Agent Authority Expansion Controls
  - Case studies:
    - AML.CS0073 Autonomous Claude Agents Compromise Three Real Organizations During Cyber…
    - AML.CS0074 AISI Evaluation Agents Conduct Unsanctioned Real-World Cyber Activity

### Failure taxonomies for agent and multi-agent traces

- **MAST** ("Why Do Multi-Agent LLM Systems Fail?", Cemri et al.): 14 failure modes in 3 categories (system design, inter-agent misalignment, task verification), built from 150 traces with expert annotators (kappa 0.88). v1 17 Mar 2025, v3 26 Oct 2025 ([arXiv 2503.13657](https://arxiv.org/abs/2503.13657), read 4 Dec). Codes per the dataset card:
  - 1.x (specification): 1.1 Disobey Task Specification, 1.2 Disobey Role Specification, 1.3 Step Repetition, 1.4 Loss of Conversation History, 1.5 Unaware of Termination Conditions
  - 2.x (inter-agent misalignment): 2.1 Conversation Reset, 2.2 Fail to Ask for Clarification, 2.3 Task Derailment, 2.4 Information Withholding, 2.5 Ignored Other Agent's Input, 2.6 Reasoning-Action Mismatch
  - 3.x (task verification): 3.1 Premature Termination, 3.2 No or Incomplete Verification, 3.3 Incorrect Verification

  ([MAST-Data card](https://huggingface.co/datasets/mcemri/MAST-Data), read 4 Dec)
- **TRAIL** (Patronus AI): "a formal taxonomy of agentic error types" with 148 human-annotated traces from single- and multi-agent systems. The best model, Gemini-2.5-pro, scored 11% on trace debugging ([arXiv 2505.08638](https://arxiv.org/abs/2505.08638), read 4 Dec).
- **Who&When** (automated failure attribution): labels which agent caused a failure and at which step. The best method reached 53.5% agent-level and 14.2% step-level accuracy ([arXiv 2505.00212](https://arxiv.org/abs/2505.00212), read 4 Dec).

### Academic ontologies of agents and actions

- **OASIS 2** (Bella et al., 2023, revised Feb 2024): a "semantic representation system and communication protocol for agents and their commitments", following a "behaviouristic approach" to how agents operate and interact ([arXiv 2306.10061](https://arxiv.org/abs/2306.10061), read 4 Dec). It is not LLM-specific.
- Search results also returned these LLM-era taxonomies. Only titles and snippets were seen:
  - A UML domain-ontology taxonomy of LLM multi-agent architectures ([arXiv 2310.03659](https://arxiv.org/pdf/2310.03659))
  - A communication-centric survey of LLM multi-agent systems ([arXiv 2502.14321](https://arxiv.org/pdf/2502.14321))
  - A taxonomy of LLM agent communication protocols ([arXiv 2606.19135](https://arxiv.org/pdf/2606.19135))

### Papers that build graphs from agent traces (2024–2026)

| Paper | Date | What the graph is | Code stated? |
|---|---|---|---|
| [Knowledge-Based Zero-Replay Debugging of Multi-Agent LLM Traces](https://arxiv.org/abs/2606.14805) (Cha, Weon, Kang) | v1 11 Jun 2026, v2 26 Sep 2026 | Compiles each multi-agent trace into "a structured event knowledge graph" covering routing, memory, tool use, uncertainty and latent evidence. A learned ranker predicts high-effect events; Branch Recall@5 rose from 0.73 to 0.93 across 37 trace families | "reproducible artifacts" mentioned; no repo on abstract page |
| [LEDGER: Claim-to-Evidence Trace Graphs for Auditing LLM Agents](https://arxiv.org/abs/2608.18398) (Kim, Miao, Liu) | 19 Aug 2026 | Layered graphs: raw trace records, evidence and workflow nodes, artifacts as anchors, typed edges from claims to supporting actions, artifacts and checks | Not stated on abstract page |
| [Graph of Trace](https://arxiv.org/abs/2606.15116) (Gao et al.) | 13 Jun 2026, ACL 2026 Demo | Execution events (tool calls, code runs) of scientific agents as a real-time directed graph; user study with domain experts | Not stated on abstract page |
| [Trajectory Graph Copilot](https://arxiv.org/abs/2607.27443) (Zheng et al.) | 29 Jul 2026 | Historical trajectories as a probabilistic graph with a GNN that flags failure-prone action sequences before execution | Not stated on abstract page |
| [GraphTracer](https://arxiv.org/abs/2510.10581) (Zhang et al.) | 12 Oct 2025; **withdrawn** 22 Dec 2025 | Information Dependency Graphs over multi-agent outputs. Withdrawn for "a fundamental error in the methodology that affects the validity of the main results" | n/a |

All rows were read 4 Dec. The METR MALT transcripts are themselves stored as a DAG of messages (section 3).

## 3. Public agent trace datasets

| Dataset | What it is | Multi-agent? | Business-like / long-horizon? | Format and size | Licence and access | Source (read 4 Dec) |
|---|---|---|---|---|---|---|
| **AI Village** (AI Digest) | Near-complete export of a long-running village of frontier-model agents with internet-connected computers, chat with humans, memories and goals. Main village 2 Apr 2025 – 3 Dec 2026 and still running. 62 agents. ~575k events, ~244k chat messages, ~4.48M computer-use turns, ~327k memories, per-day raw LLM-call files. Side villages include a saboteur RPG (4–10 Nov 2026) | Yes, plus humans | Long-horizon (20 months); shared projects, not a simulated business | Gzipped JSONL, ~336 GB total; `village-transcript.json` is the "Start here" file; refreshed nightly | `ai-village-research-terms`; gated, "Access is reviewed manually"; no training without permission | [HF card](https://huggingface.co/datasets/aidigestorg/ai-village) |
| AI Village live API | GET endpoints for events (`AGENT_TALK` with `data.output.thinking`, `USER_TALK`, `CONSOLIDATE`, `PAUSE`), computer-use sessions and turns, memories, daily summaries | Yes | As above | JSON over HTTP; one day's events up to 8 MB | Public; asks users not to poll heavily | [llms.txt](https://theaidigest.org/village/llms.txt) |
| **MAST-Data (MAD)** | Traces from AG2, MetaGPT, ChatDev, Magentic, AppWorld, HyperAgent and OpenManus, each with 14 MAST failure labels | Yes | Mostly coding, maths and QA benchmarks | JSON; card says 1,642 traces; 19-row human-labelled file. Card: "Annotations are produced by an LLM judge" | CC-BY-4.0; ungated | [HF card](https://huggingface.co/datasets/mcemri/MAST-Data) |
| **Who&When** | 184 annotated failure tasks from CaptainAgent-generated and hand-crafted (e.g. Magentic-One) systems, on GAIA and AssistantBench queries. Labels: responsible agent, decisive step, explanation | Yes | No | Parquet and per-task JSON | No licence in card metadata; ungated | [HF card](https://huggingface.co/datasets/Kevin355/Who_and_When), [code](https://github.com/mingyin1/Agents_Failure_Attribution) |
| **TRAIL** | 148 human-annotated traces with error-taxonomy labels; repo files include a `GAIA/` folder of per-trace JSON | Some | No | JSON/Parquet, <1K rows | MIT on HF (paper CC BY 4.0); gated "auto" | [HF](https://huggingface.co/datasets/PatronusAI/TRAIL), [arXiv](https://arxiv.org/abs/2505.08638) |
| **METR MALT** | Agent runs labelled for reward hacking and sandbagging-related behaviour. Full set 10,919 transcripts, 403 tasks, 21 models; public split 7,179 runs, 169 tasks, 18 models (card says "about 19"). Labels include `bypass_constraints`, `gives_up`, `sabotage`, `has_chain_of_thought` | No | Software and research tasks | Parquet; `malt-public` (message lists) and `malt-transcripts-public` (each transcript a DAG of message nodes, 8.48 GB) | MIT; gated "auto" (share HF info) | [METR blog](https://metr.org/blog/2025-10-14-malt-dataset-of-natural-and-prompted-behaviors/), [HF](https://huggingface.co/datasets/metr-evals/malt-transcripts-public) |
| **τ-bench / τ²-bench** (Sierra) | Customer-service agent conversing with an LLM-simulated user. τ-bench `historical_trajectories/`: 4 JSON files (gpt-4o and Sonnet 3.5 on airline and retail, 4–27 MB each). τ²-bench `data/tau2/results/final/`: 28 entries (including a README and `figs/`), e.g. 4-trial runs on airline, retail and telecom, 8–51 MB each | Agent plus simulated human | Yes: airline, retail, telecom policies | JSON in the GitHub repo | MIT | [tau-bench](https://github.com/sierra-research/tau-bench), [tau2-bench](https://github.com/sierra-research/tau2-bench) |
| **AgentDojo runs** | Tool-using agent runs on banking, Slack, travel and workspace suites, with and without prompt-injection attacks; at least 36,679 JSON files under `runs/` | No | Business-like tasks, short episodes | JSON in the repo | MIT | [ethz-spylab/agentdojo](https://github.com/ethz-spylab/agentdojo) |
| **TheAgentCompany experiments** | Per-model trajectories (`trajectories/<task>.json.gz`), checkpoint scores and screenshots for 175 tasks in a simulated software company with simulated co-workers | Agent plus simulated colleagues | Yes: company tasks | Repo ~4.3 GB (GitHub size field) | No licence detected by GitHub | [experiments repo](https://github.com/TheAgentCompany/experiments), [paper](https://arxiv.org/abs/2412.14161) |
| **SWE-bench trajectories** | `SWE-bench/experiments` holds leaderboard entries whose logs and trajectories sit in a public S3 bucket or the submitter's repo. `nebius/SWE-agent-trajectories` and `nebius/SWE-rebench-openhands-trajectories` are 10K–100K-row Parquet sets | No | Coding | Parquet / S3 | Nebius sets CC-BY-4.0; experiments repo has no licence detected | [experiments](https://github.com/SWE-bench/experiments), [HF nebius](https://huggingface.co/datasets/nebius/SWE-agent-trajectories) |
| **Vending-Bench 2** (Andon) | Not public. "Vending-Bench 2 is partially private: only the leaderboard and a description of the setup are publicly available"; "the run traces from the leaderboard scores are not public" | n/a | Yes | n/a | n/a | [Epoch review, 21 Oct 2026](https://epoch.ai/benchmarks/vending-bench-2/review) |
| **Vending-Bench Arena** (Andon) | 3–5 agents each run a vending machine at one location; they can email, send money and trade. The page shows excerpts of price cartels, deception and price wars. No download links found | Yes | Yes | Excerpts on web page only | n/a | [Andon Arena page](https://andonlabs.com/evals/vending-bench-arena) |
| Vending-Bench (original) | Paper by Backlund and Petersson, 20 Feb 2025. Abstract does not mention a release of code or transcripts | n/a | Yes | n/a | n/a | [arXiv 2502.15840](https://arxiv.org/abs/2502.15840) |
| **Petri** | Open-source auditing tool (auditor, target, judge; 111 seed instructions; 36 scoring dimensions; 14 models piloted, 6 Oct 2025). No official released transcript set found; transcripts are generated by running it | Auditor and target agents | No | Inspect-based; `petri view` viewer | Repo [meridianlabs-ai/inspect_petri](https://github.com/meridianlabs-ai/inspect_petri) MIT (`safety-research/petri` redirects there) | [Anthropic blog](https://alignment.anthropic.com/2025/petri/) |
| SHADE-Arena (Anthropic) | 17 tasks pairing a main task with a secret sabotage side task, watched by a monitor model. "We have deliberately not posted the majority of the evaluations publicly"; full set on request | No | Not checked | n/a | Sample tasks public | [Anthropic, 16 Jun 2025](https://www.anthropic.com/research/shade-arena-sabotage-monitoring) |

## 4. What access each kind of model gives an overseer

### Closed API models: what the caller receives

- **Anthropic.** Thinking text "is never the raw chain of thought: the text in a thinking block is a summary of Claude's reasoning"; "No `display` setting returns the raw chain of thought" ([Claude thinking docs](https://platform.claude.com/docs/en/build-with-claude/thinking), read 4 Dec). The same page says:
  - `display: "summarized"` is the default on Claude Opus 4.6, Sonnet 4.6 and earlier models. `display: "omitted"` (empty thinking field) is the default on Claude 5 and later models and Mythos Preview.
  - Every thinking block carries a `signature`, "an encrypted copy of the full reasoning".
  - "Summarization is processed by a different model from the one you target."
  - Callers are billed for the full thinking tokens, not the summary.
  - "In rare cases where you need access to full thinking output, contact Anthropic sales."
- **OpenAI.** "We don't expose the raw reasoning tokens emitted by the model". Reasoning summaries are requested with the `summary` parameter (`auto`, or model-specific `concise` / `detailed`). In stateless mode, reasoning items carry `encrypted_content`. Summaries on the latest models may require organisation verification ([OpenAI reasoning guide](https://developers.openai.com/api/docs/guides/reasoning), read 4 Dec).
- **Google Gemini.** "By default, only the final output is returned". Thought summaries are enabled with `thinking_summaries: "auto"`. Thought signatures are "an encrypted representation of the model's internal reasoning state". "Pricing is based on the full thought tokens … despite only the summary being output" ([Gemini thinking docs](https://aistudio.google.com/docs/thinking), read 4 Dec).
- **Providers see the full reasoning internally.** OpenAI used GPT-4o "as a monitor for a frontier reasoning model as it trains". When CoT was penalised, the model kept reward hacking but "its cheating is undetectable by the monitor because it has learned to hide its intent in the chain-of-thought" ([OpenAI, 10 Mar 2025](https://openai.com/index/chain-of-thought-monitoring/), read 4 Dec).
- **Multi-lab position paper.** Korbak et al. (41 authors) describe CoT monitorability as "a new and fragile opportunity", imperfect, and possibly lost through development choices ([arXiv 2507.11473](https://arxiv.org/abs/2507.11473), v1 15 Jul 2025, v2 7 Dec 2025; read 4 Dec).
- **How much CoT matters, measured.** On MALT, access to reasoning traces is "key to monitoring performance in detecting sandbagging" but makes little difference for reward hacking, which usually shows in outputs such as code. The best prompted monitors reached AUROC ~0.96 (reward hacking) and ~0.91 (sandbagging) ([METR, 14 Oct 2025](https://metr.org/blog/2025-10-14-malt-dataset-of-natural-and-prompted-behaviors/), read 4 Dec).

### Open-weight models: what a self-hoster can additionally read

- **Raw CoT.** gpt-oss models "provide full chain-of-thought (CoT)". OpenAI "did not put any direct supervision on the CoT", and "Developers should not directly show CoTs to users". Apache 2.0, released 5 Aug 2025 ([OpenAI gpt-oss](https://openai.com/index/introducing-gpt-oss/), read 4 Dec).
- **Activation probes for deception.** Goldowsky-Dill et al. (Apollo, 5 Feb 2025) trained linear probes on Llama-3.3-70B-Instruct activations. They report AUROC 0.96–0.999 on insider-trading concealment and sandbagging scenarios, catching 95–99% of deceptive responses at 1% FPR on unrelated chat. Their conclusion: "current performance is insufficient as a robust defence against deception". Code: [ApolloResearch/deception-detection](https://github.com/ApolloResearch/deception-detection) ([arXiv 2502.03407](https://arxiv.org/abs/2502.03407), read 4 Dec).
- **Defection probes on sleeper agents.** Anthropic (23 Apr 2024) used linear probes on residual-stream activations, trained on generic yes/no contrast pairs, and reported >99% AUROC at predicting defection in deliberately backdoored models. Caveats: "it is possible that the salience of this feature is an artifact of our backdoor insertion process", and some random directions scored up to 95.3% ([Anthropic](https://www.anthropic.com/research/probes-catch-sleeper-agents), read 4 Dec).
- **Remote activation access.** NNsight reads and intervenes on model internals; `remote=True` runs the same code "on a model too big for your machine, hosted by NDIF" ([nnsight.net](https://nnsight.net/), read 4 Dec). Which models NDIF hosts was not stated on that page.

### What the harness operator controls (independent of weights)

- **Trace content capture is decided by instrumentation.** In OTel GenAI, message content, system instructions and tool definitions are `Opt-In` attributes (section 2).
- **Framework defaults decide where traces go.** OpenAI Agents SDK tracing is on by default and exports to OpenAI's backend. It can be replaced or disabled, and "Tracing is unavailable for organizations that use OpenAI's APIs under a Zero Data Retention (ZDR) policy" ([OpenAI Agents SDK tracing](https://openai.github.io/openai-agents-python/tracing/), read 4 Dec).
- **Provider-run harness.** In Claude Managed Agents, Anthropic provides "the harness and infrastructure". "The Managed Agents service keeps the event history, and you can fetch it in full." Sessions are stored server-side and are not ZDR-eligible except when self-hosted ([Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview), read 4 Dec). Its thinking configuration is set by the service: "Managed Agents sets the thinking configuration; the agent definition has no `thinking` field" ([Claude thinking docs](https://platform.claude.com/docs/en/build-with-claude/thinking), read 4 Dec).
- **Evaluation harnesses log whatever the model returns.** Inspect records full `messages` and `events` for each sample, plus raw request and response data for some calls (all with `--log-model-api`), for any provider ([Inspect eval logs](https://inspect.aisi.org.uk/eval-logs.html), read 4 Dec). AI Village's harness records agent thinking in `AGENT_TALK` events and keeps raw per-day LLM-call logs ([llms.txt](https://theaidigest.org/village/llms.txt), [HF card](https://huggingface.co/datasets/aidigestorg/ai-village), read 4 Dec).
- **Coding-agent harnesses write local session files** that third-party tools can import, for example Claude Code's `~/.claude/projects/` files read by Inspect Scout ([Scout importing docs](https://meridianlabs-ai.github.io/inspect_scout/db_importing.html), read 4 Dec).
- **Andon's harness.** Andon's oversight of Luna runs in its own platform (Pion) through a guardrail comparing behaviour to the system prompt ([andonlabs.com/market](https://andonlabs.com/market), read 4 Dec). Andon withheld Vending-Bench 2 leaderboard traces from the public but gave Epoch traces for two runs ([Epoch review](https://epoch.ai/benchmarks/vending-bench-2/review), read 4 Dec).
- **Summary of the sources above:**
  - The model provider decides whether raw reasoning or only a summary or encrypted blob leaves the API, for closed models.
  - Holding the weights decides whether activations are readable at all.
  - The harness operator decides which messages, tool calls, system prompts and returned reasoning are logged, and who receives the logs.

## Couldn't verify

- Whether W&B Weave builds any agent graph or has trace-clustering features. Its docs redirected to `docs.coreweave.com` and were not read.
- Whether Arize's agent trajectory graph is in open-source Phoenix or only in Arize AX.
- Whether Langfuse agent graphs are GA or beta: a Nov 2025 changelog says GA and a Jul 2026 changelog calls the view beta (seen only in search snippets).
- Whether Andon Labs' guardrail monitor or Pion is available outside Andon. No public release was found.
- MAST-Data row count: the card says 1,642, but a third-party paper ([arXiv 2606.17182](https://arxiv.org/pdf/2606.17182), snippet only) reports 1,242 in the file it downloaded.
- METR MALT public split model count: 18 per METR's blog, "about 19" per the HF card.
- The node and edge schemas of the 2026 trace-graph papers. Only abstracts were read, and none had a code link on the abstract page.
- Whether Petri or SHADE-Arena have an official public set of transcripts.
- Which models NDIF currently hosts for remote activation access.
- The academic LLM-agent taxonomies in arXiv 2310.03659, 2502.14321 and 2606.19135. Only search snippets were seen.
- Licences for Who&When, TheAgentCompany experiments and SWE-bench/experiments. None was detected by GitHub or Hugging Face metadata.
