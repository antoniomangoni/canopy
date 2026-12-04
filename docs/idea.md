# The idea

**Dated:** 4 Dec 2026
**Track:** [The Autonomous Company](track-2-the-autonomous-company.md)

An oversight system for one organisation run by agents. It monitors the agents, reads their traces, and maps each trace onto an ontology of agent actions. The result is a knowledge graph.

The graph is how a person sees the organisation. It shows how agents interact with each other and with the system, and it is where something off becomes visible.

## Open and closed models

Both kinds of model use the same ontology of actions.

- **Closed models** are observed from the outside: actions, tool calls, messages, and changes in the environment. That is what a platform like Pion exposes.
- **Open models** can also attach internal signals, when the runtime exposes them, to the same actions.

## What this takes up

From the Fixathon approaches listed in the [research notes](track-2-research-notes.md): monitoring that chooses what a human must see, records and evidence an investigation can rely on, and spot checks that catch misaligned behaviour while the system is running.

The facts this sits on are in those notes: Andonos as the overseer a human already talks to, subagents talking over an internal messaging system, a guardrail that compares behaviour to the system prompt, no described audit log or trace API, and a human board that caught some failures and missed others.
