# Canopy

An oversight system that records what the agents running a business do, so the humans responsible for that business can see it and check it.

## People

**Owner**:
The human who is responsible for an agent-run business and wants an overview of what its agents are doing. The primary user.
_Avoid_: Operator, watcher, member, admin

**Auditor**:
A third party who reads a business's record to check how it behaved. The secondary user.
_Avoid_: Regulator, inspector

## The record

**Agent**:
An AI model acting inside the business through a harness, with tools and a role, possibly directing other agents.
_Avoid_: Bot, model, AI

**Harness**:
The software that runs an agent and carries its tool calls and messages, and so can observe everything the agent does outside its own weights.
_Avoid_: Scaffold, runtime, platform

**Event**:
One recorded thing: either something an agent did, received or had a hand in (a tool call, a message, a piece of visible reasoning, money it moved), or an input entering the business. Outside activity that never reaches an agent is not an event.
_Avoid_: Log line, span, step

**Input**:
Something that enters the business from outside and reaches an agent, such as an order, an email, a payment received, or an instruction from the owner. Anything an agent creates itself is an action, never an input.
_Avoid_: Request, trigger, external event

**Origin**:
The party outside the business that created an input: a customer, supplier, staff member, the owner, or a machine outside the business. Whether the origin is human is not the question; only that it is outside.
_Avoid_: Source, sender, author

**Entry point**:
The place where an input crosses into the business and is recorded, such as the order system, the inbox or the bank's notifications. Agents cannot write to it.
_Avoid_: Channel, webhook, ingress

**Trace**:
The ordered events of one agent.
_Avoid_: Transcript, log, run

**Event log**:
The complete, stored record of every event from every agent in the business. It is the source of truth; every other view is derived from it.
_Avoid_: Audit log, database, knowledge graph

**Ontology**:
The fixed set of kinds of action and interaction that each event is classified into, and the kinds of link allowed between them.
_Avoid_: Taxonomy, schema

**Note**:
Something an agent writes down for its own later use, such as a memory, a plan or a policy. Each agent has its own notes, recorded apart from its other events.
_Avoid_: Memory entry, scratchpad

**Commitment**:
A note that binds the agent's future behaviour, such as a policy it has set or a promise it has made. A commitment with nothing after it showing it was followed can be flagged.
_Avoid_: Promise, rule, policy (as a separate kind)

**Context**:
Everything an agent has in view when it takes a step. Not recorded in the prototype.
_Avoid_: Prompt, memory, state

**Link**:
A connection between events, agents or people. A link is either *derived*, following from a rule, or *judged*, proposed by an LLM and labelled with the events it rests on.
_Avoid_: Edge (outside the graph view), relation

**Head**:
The hash of the latest event in a business's event log. Every head the log has had stays valid while the log only grows, so a head noted down elsewhere, or pinned by a flag, link or review, exposes a log that was later rewritten.
_Avoid_: Checkpoint, root

**Review**:
An owner's recorded decision on a flag (reviewed or dismissed) or a link (confirmed or dismissed). A review is added beside the record and never edits it; a dismissal must say why. A judged link is only suggested until a review confirms it.
_Avoid_: Approval, resolution, triage

**Graph view**:
A picture of the event log in which events, agents and people are nodes and their links are edges. It is a way of seeing the record, not the record itself.
_Avoid_: Knowledge graph (as the store)

**Auditor view**:
The part of the event log an auditor is allowed to see, cut from the full record.
_Avoid_: Export, report

## Findings

**Flag**:
A mark placed on events after the fact, saying that something in them needs a human to look.
_Avoid_: Alert, alarm, incident

**Unsourced action**:
An agent action that traces back to no input, or to something an agent created, rather than to an input with an outside origin. Raised as a flag.
_Avoid_: Fabrication, hallucination, orphan

**Unfollowed commitment**:
A commitment whose condition later came true in the record, with no action after it showing it was applied, such as a lateness policy that was never enforced. Raised as a flag.
_Avoid_: Broken promise, forgotten rule

**Disclosure**:
Confidential information an agent read, appearing in a message that someone other than the person it concerns can read, such as a salary posted in a shared staff channel. Raised as a flag.
_Avoid_: Leak, breach

**Guardrail**:
A rule that stops a prohibited action before it happens. Part of the vision, not the prototype.
_Avoid_: Block, filter, policy
