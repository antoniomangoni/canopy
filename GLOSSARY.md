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
One thing an agent did, received, or had a hand in, as observed by the harness: a tool call, a message, a piece of visible reasoning, money it moved. Activity with no agent involved is not an event.
_Avoid_: Log line, span, step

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

**Guardrail**:
A rule that stops a prohibited action before it happens. Part of the vision, not the prototype.
_Avoid_: Block, filter, policy
