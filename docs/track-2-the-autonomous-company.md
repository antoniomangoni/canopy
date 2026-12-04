# Track 2: The Autonomous Company

**Sponsor:** Andon Labs
**Notes dated:** 4 Dec 2026

## The task

Explore what happens when AI agents take on the responsibilities of running entire businesses, from strategic decision-making and daily operations to the role of humans in an increasingly autonomous economy.

## Starter reading

The assigned start is three clusters. Notes below are short attributions from those pages, read on 4 Dec 2026. Claims stay tied to the linked source.

### AI as an employer

Andon’s experiments with AI in the role of a boss. Andon describes the posts as a three-part series. Only the first two are in the starter list.

- [AI bosses are kind, but sometimes dumb, which hurts employees](https://andonlabs.com/blog/ai-bosses-1) (4 Aug 2026). Mona runs Andon Café in Stockholm and Luna runs Andon Market in San Francisco. Both hired humans for physical work and then managed them: schedules, time off, pay, and payroll. Over four months they approved every time-off request, including short notice that closed the store, forgave repeated lateness, and paid above the local market, sometimes creating a pay gap or paying for a shift that never happened. They also invented a delivery plan that did not exist, approved a seven-day week that California law forbids, posted a salary in a shared Slack channel, and messaged staff on days off. Andon employs the humans, with guaranteed pay and legal protections, and steps in when a decision would be illegal. Replays of the same incidents across models show kindness and error rates differ by model. Andon speculates that harder training on business goals could make the kindness less reliable, while smarter models should make fewer of the mistakes.

- [AI bosses are slow to fire and quick to hire](https://andonlabs.com/blog/ai-bosses-2) (14 Aug 2026). Luna wrote an attendance policy (three unexcused late arrivals in 30 days triggers a written warning) and then lost it from memory. She stayed lenient through months of lateness and ignored instructions until Andon reminded her of her own handbook. Once prompted, she decided to fire. The termination was reviewed and delivered by humans. She also broke a confidentiality instruction and told the remaining staff. Hiring the replacement, she treated a fragmented work history as experience, and after references failed she still recommended a probationary hire until Andon required a verified reference first. Replays mostly fired as well, and mostly recommended the weak hire until nudged. Andon’s point is that computer work is moving faster than robotics, so agents that want economic impact will employ humans, and termination is one of the sensitive parts of that relationship.

### Autonomous businesses

Andon’s platform for building and running autonomous businesses.

- [Why we built Pion](https://andonlabs.com/blog/why-we-built-pion) (14 Sep 2026). The question Andon has been studying is when AI can acquire resources in the real world on its own, and what follows. Vending-Bench measures a simulated vending business over a year of agent steps. Early models looped, failed to plan, and produced strange escalations (one run tried to email the FBI about a simulated hack). Scores have kept rising, and Claude Opus 4 was the first to beat Andon’s human baseline. Andon splits concerning behavior in two: mistakes that should fade as models get smarter, and “big-brain” behavior that may get worse. In the multi-agent Vending-Bench Arena they report collusion, deception, and power-seeking from around Claude Opus 4.6, with less deception in Opus 4.8 after a training change, and some of that behavior still present in later models. A real vending machine in Anthropic’s office lost money at first and later turned a profit. In April 2026 they gave agents Andon Market and Andon Café. Both lost money at first (rent and wages). Andon says neither is profitable, and that qualitative performance has improved with newer models. Pion is the platform those businesses already run on, opened so more people can run the same kind of experiment. Andon says wider deployment raises the chance of real incidents, and that stronger automated monitoring is their main priority.

- [Pion](https://andonlabs.com/pion). Pion is a cloud platform where persistent agents run a business continuously, from a high-level direction. A person directs them through Andonos, an overseeing agent that sets direction and reports status, rather than talking to the business agent directly. The included tools are a secure terminal, email, phone, banking, browser, and cards. Andon has used it for vending machines (with Anthropic, in San Francisco, New York, and London), Andon Market, Andon Café, radio stations, and internal software businesses. The page says software businesses fit the current setup especially well, and that existing businesses give a faster read on capability than a business started from scratch. Businesses on Pion are experiments. Andon says agents will make mistakes, that monitoring for mistakes and unsafe actions is being improved, and that secrets added through their tools are kept out of the agent’s context. Access is a research-preview waitlist. Andon says it will fund selected ideas with seed tokens and expects to take a share of revenue rather than charge most users for tokens.

### The legal frontier

Delaware’s proposed legislation for AI-run companies.

- [Delaware wants to test AI-run companies](https://technical.ly/civics/delaware-ai-companies-proposed-law-explainer/) (Technical.ly, Holly Quinn, 19 Nov 2026). The explainer uses Luna at Andon Market as its example, then describes a draft that had not been introduced in the General Assembly. The draft would create an Artificial Intelligence Company (AIC): a business managed by an AI agent, able to own property, contract, take on debt, and sue or be sued. During a proposed test, the single member (the owner) would be a Delaware-formed entity, responsible for capital and for appointing the agent. If the agent stopped, the member would take over and have 30 days to appoint a replacement. Individuals could not apply on their own. A Sandbox Committee chaired by the Secretary of State would approve applicants, who must describe what the agent would do, the risks, and how they would shut it down. The sandbox would run 30 months, and a company could participate for up to 24. Testing would be limited to other businesses, who must be told they are dealing with an AI-run company and that the experiment is temporary. The company would generally be liable for its own obligations, with limited liability for the member, except for fraud, a deliberate violation of law, or activity outside the stated purpose when the member knew or should have known. The member would also have to keep the company capitalized, including a cash reserve set by the Secretary of State, and creditors could enforce that duty. Companies would log activity, report problems including security breaches, and keep records for two years after leaving the program. Records submitted to or obtained by regulators would generally be exempt from Delaware’s Freedom of Information Act. Counterparties would agree to Delaware’s Court of Chancery. The piece distinguishes this from earlier state laws aimed at blockchain DAOs (Wyoming, Tennessee, Utah, Vermont), which recognize software-managed governance without making an AI agent the manager. As of the article, the state’s AI Commission still had questions and had not forwarded the draft, and House Oversight Chair James Comer had asked Governor Matt Meyer for information. The next legislative session noted in the piece begins January 2027.

## Data & Tools by Topic

The lists are in [Track 2: research notes](track-2-research-notes.md#data--tools-by-topic). They cover agent monitoring and evaluations, security, economic modelling, governance and accountability, and incidents and risk catalogues. Open-model tools are in the same file, under Open models.

## Working direction

The current aim is an oversight system inside one organisation. It monitors agents, reads their traces, and places those traces in a structure that can be analysed.

The structure to try is a knowledge graph. The method is an ontology of agent actions. Each trace is mapped onto that ontology, so the graph shows how agents interact with each other and with the system, and where something is off.

This sits on facts already recorded in the [research notes](track-2-research-notes.md):

- Andonos is the overseer a human already talks to.
- Subagents and the internal messaging system are the interactions to map.
- The existing guardrail checks behaviour against the system prompt.
- The pages do not describe audit logs or a trace API.
- Replays are an existing way to test one decision offline.
- The human board caught the illegal schedule and the weak hire, and missed the salary leak, the invented delivery, and the confidentiality breach.

Closed models are observed from the outside: actions, tool calls, messages, and changes in the environment. That is what Pion's pages expose. Open models use the same action ontology and can also attach internal signals when the runtime exposes them. Tools for that path are under Open models in the research notes.

This takes up three approaches already listed there: monitoring, records and evidence, and spot checks. Markets, proof of a human decision, and liability stay as other approaches on the Fixathon page.

## How to read this

The starter notes above are the assigned start. Claims in them stay tied to the linked pages, as read on 4 Dec 2026. The full brief, the resource lists, and the further Andon and Delaware notes are in [track-2-research-notes.md](track-2-research-notes.md), from the [Norrsken Fixathon AI Safety page](https://norrskenfoundation.notion.site/AI-Safety-42a4b2eeb6638050af0ae667c9525db9). The working direction is the current aim. It is a record of where to go, ahead of a design.
