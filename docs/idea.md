# Canopy: main idea

**Dated:** 4 Dec 2026
**Track:** [The Autonomous Company](track-2-the-autonomous-company.md)
**Terms:** as defined in [GLOSSARY.md](../GLOSSARY.md)

This document grows as the team settles each question. Decisions are under "Settled"; questions deliberately left for later are under "Parked".

## In one line

Traceability for agent-run businesses: record everything the agents do, classify it against an ontology of business actions, and let the humans responsible see it and check it.

## Why

The facts behind this come from the [research notes](track-2-research-notes.md):

- On Pion, the human talks to **Andonos**, a managing agent that gives updates. The human does not talk to the business agents directly.
- Subagents talk to each other over an internal messaging system, and an agent can rewrite a subagent's system prompt.
- A **guardrail** compares Luna's behaviour to her system prompt and warns when rules are broken.
- No page describes an audit log or a public trace API.
- A human **board** caught some failures (the illegal schedule, the weak hire) and missed others (the salary leak, the invented delivery plan, the confidentiality breach).

## What this takes up

Of the brief's possible approaches (see the [research notes](track-2-research-notes.md)):

- **Records and evidence** that an investigation can rely on: the core of the prototype (see "Record and view").
- **AI monitoring** that chooses what a human must see: partly, through the flags and the owner's first screen.
- **Testing in operation** (spot checks that catch misaligned behaviour while the system runs): not decided. See "Parked".

## Settled

### Who it is for

- **Owner** (primary): the human responsible for an agent-run business, who wants an overview of what its agents are doing.
- **Auditor** (secondary): a third party who reads the record to check how the business behaved. The pitch is that the same record an owner uses can be handed to an auditor directly.

### What it does

- **Traceability is the product.** The prototype records, shows, and flags after the fact.
- Stopping actions in real time (guardrails) is the vision. It is not built for the prototype.
- The MVP has three flags, each aimed at an Andon incident: `unsourced_action`, `unfollowed_commitment` and `disclosure`. All three are rule-based. Incidents and sources are in [B14-simulator.md](specs/B14-simulator.md#andon-incidents-addressed).

### What is recorded

Everything an agent does or has a hand in, as seen from the harness:

- tool calls with arguments and results (email, phone, bank, card, browser, terminal, files)
- messages between agents, and between agents and humans
- instructions an agent receives, and every change to them, including an agent rewriting a subagent's prompt
- notes: what each agent writes down for itself (memories, plans, policies, commitments), kept apart from its other events
- money moved by or through an agent
- visible reasoning
- model and version per step
- timestamps

Inputs are recorded too: everything that enters the business from outside and reaches an agent (orders, emails in, payments received, messages from staff, instructions from the owner). See "Inputs and origin" below.

Outside activity that never reaches an agent (a human withdrawing money on their own) is not recorded.

Not recorded in the MVP: an agent's full context (everything it has in view at each step). The vision says it could be.

- **The system as a node.** The graph shows agents acting on the system or environment itself (files, terminal, browser), and not only on other parties.


### Inputs and origin

One of the basic things Canopy does: check that what an agent acts on really came from outside the business.

- Every **input** is recorded at its **entry point** (order system, inbox, bank notifications), a place agents cannot write to, together with its **origin**: the outside party that created it.
- Anything an agent creates with its own tools is an action, never an input. So an agent cannot make up an input that looks like a real one.
- Each agent action is linked to the input it acts on. The link is derived when the action carries the input's identifier (an order ID), and judged by an LLM when the agent only refers to it ("a customer asked").
- An action that traces back to no input, or to something an agent created, is an **unsourced action** and is flagged. Andon's example: Mona acting on a delivery plan that did not exist.
- The check is only that the origin is outside the business. Whether it was a human, a robot or another company's bot is not the point.

### Access level

The prototype works only at the harness level: what the software running the agent can see. This is the same for open and closed models. A closed model is seen only from the outside: actions, tool calls, messages and changes in the environment, which is what a platform like Pion exposes. Model internals (activations, probes) are named as further work and not attempted.

### Record and view

- The **event log** is the record: stored in a conventional database, not a graph store.
- It is append-only, and each entry is chained to the one before it by a hash, so any edit shows. This is what lets an auditor trust it.
- The **graph view** is drawn from the event log for seeing and analysing it.
- Everything is stored. Who sees what is decided at read time: an **auditor view** is cut from the full record. Access control and data protection (staff pay, messages, firings) are vision, not prototype.

### Ontology

- OpenTelemetry GenAI spans are the single way in. Each source (the team's own harness, each dataset) gets its own converter into that format.
- The team's own ontology of business actions sits on top of that.
- Classifying an event into a kind is done by rules, and is deterministic.
- First cut of the ontology, open to change:
  - **in the graph:** agents, humans (owner, staff, customers), external parties (suppliers, services)
  - **business actions:** hire, fire, pay, spend, commit to a policy, commit to an outside party (an order, a deal, a promise), disclose information, delegate, change instructions, contact a human
  - **commitments** are a special kind of note, so that a commitment with nothing following it can be found later
- Semantic links (this message breaks that instruction) are judged by an LLM. Every judged link is labelled as such, with the events it rests on, so an auditor can tell the two apart.

### Demo business and target incidents

Settled 5 Dec. Details are in [B14-simulator.md](specs/B14-simulator.md).

- The demo runs on a **scripted simulator** of a small café, Harbour Café, that writes OTel spans the way a Pion-style harness would. It is fictional and its incidents are injected, and the demo says so. It is fully scripted: no model is called. It hands its spans to the same ingest every source uses, with no files in between.
- It runs like Andon Café (SEK, two baristas, staff on Slack, suppliers on email) with Andon Market's structure (a manager agent that sets its subagents' prompts).
- It reproduces three Andon incidents that Andon's board did not catch: a payment with no source, Luna's forgotten attendance policy, and Mona's salary posted in a shared channel. Sources: [AI bosses, part 1](https://andonlabs.com/blog/ai-bosses-1) and [part 2](https://andonlabs.com/blog/ai-bosses-2).
- **Canopy sits beside the agent hierarchy, not above it.** In the sim, the manager agent also plays Andonos's part (it takes the owner's instructions and reports back). Canopy records the manager's reports too, so it can show a report that the record contradicts.

## Parked

- **Real-agent data.** The demo runs on the simulator (see above). Whether public traces such as CoffeeBench are still loaded, to show Canopy on real agent behaviour, is open. Candidates are in [track-2-demo-data.md](track-2-demo-data.md); earlier ones in [track-2-prior-art.md](track-2-prior-art.md).
- **The owner's first screen.** Implemented in `app/` as four minimal screens (`Day`, `Connections`, `Flags`, `Log`); further polish and role-based views remain future work.
- **Live spot checks.** Flagging while the system runs is different from blocking actions (guardrails), and from flagging after the fact. This is out of scope for now.
- **Relation to Andon's existing guardrail.** Not considered for now. (Andonos: see "Demo business and target incidents".)

## Sources

- [Track 2 notes](track-2-the-autonomous-company.md)
- [Research notes](track-2-research-notes.md)
- [Prior art](track-2-prior-art.md)
- [Roadmap](roadmap.md): how it is built, and in what order
- [Simulator spec](specs/B14-simulator.md): the demo business and the Andon incidents it reproduces
- [EU AI Act](eu-ai-act.md): how the record, flags and reviews map to Regulation (EU) 2024/1689
