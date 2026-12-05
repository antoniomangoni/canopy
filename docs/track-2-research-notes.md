# Track 2: research notes

**Notes dated:** 4 Dec 2026
**Companion to:** [track-2-the-autonomous-company.md](track-2-the-autonomous-company.md)

These notes hold what the companion file does not yet have: the full Track 2 brief, the data and tools that apply to it, extra detail from Andon's own pages, and how other sources disagree about the Delaware draft. This file records facts only. Each claim is tied to its source as read on 4 Dec 2026.

## The full brief

The companion file quotes the short task line from the data section. The brief itself says more. It is quoted here from the Fixathon AI Safety page.

### Framing

> For all of human history, every organisation has been run by humans, and society is built around this fact. Companies, for example, are kept in check by the people inside them. Employees can refuse to break the law, whistleblowers can raise the alarm, and executives are held accountable for what happens. The world will soon find itself with many organisations where little of this applies.

> AI agents are now being put in charge of running businesses wholly autonomously. Every decision, from what products to sell to whether to keep or fire someone, is made by an AI, and thousands of those decisions are never read by a human.

The brief asks three questions: What will be the consequences? How should society adapt? Can this be made safe?

### Assignment

> Develop a prototype that helps humans and regulators keep oversight of AI that operates autonomously over weeks, months, and years. Your solution could work inside one organisation, exploring how an owner, regulator or independent third party could know what the AI is doing, detect when something goes wrong and intervene. Or it could work at the level of society, exploring what laws, market rules or technology will be needed once many organisations are run by AI.

### Output

> Build a prototype or proof of concept that demonstrates how autonomous AI organisations could be monitored, governed or held accountable. Your solution could take the form of an oversight tool, an auditing system, a simulation, a verification mechanism or a policy proposal applied to a concrete scenario.

> Explain what risk your solution addresses, demonstrate how it works and how it could help humans maintain meaningful oversight as AI systems become increasingly autonomous.

### Possible approaches (the brief offers these as inspiration)

**Organisational level**

- **AI monitoring:** systems that decide which of thousands of actions a human needs to review.
- **AI auditing AI:** systems that check whether AI-run monitoring tools can themselves be trusted.
- **Records and evidence:** logs and explanations that investigations can rely on.
- **Testing in operation:** spot checks, drills and honeypots that catch misaligned behaviour in deployed systems.
- **Structural checks:** separation of duties, permissions and budgets; institutional design for organisations made of agents.
- **Red-teaming:** showing how AI can evade mechanisms like the ones above.

**Societal level**

- **Markets:** what happens when anyone can spin up an AI-run company to compete with an existing business, and when AI-run companies compete with each other. The brief suggests macro- or microeconomic models, or agent-based simulations, with reported results.
- **Human decisions:** how a company can prove, internally or to an outside party, that a human made a decision, and how a business can make sure its counterparty is human.
- **Law and liability:** what would follow if AI could legally form and run companies, how liability should work, and whether autonomous businesses should need special insurance. The brief points to Delaware's proposed AICs.

## Judging and logistics that affect scope

From the Fixathon pages:

- **Jury:** the AI Safety jury is drawn from Verifiable Compute AI, Andon Labs, Lovable, Founders House and Norrsken. One winner per challenge, with judging running into January 2027.
- **Overall criteria:** A. Problem; B. Solution and AI; C. Impact and path forward; D. Team and submission. The detail under each heading was not readable. The jury also applies challenge-specific criteria.
- **Organiser guidance:** build with AI at the core, as the engine of the solution and not only as a build tool.
- **Submission:** due 5 Dec 2026 at 16:00, with no extensions. It includes a Google Slides deck treated as a real pitch, a 45–60 s demo video with voiceover, and a prototype link if there is one.
- **Expert feedback:** 5 Dec, 11:00–13:00.
- **Credits:** Claude API, Lovable and Nebius for every participant.

## Data & Tools by Topic

The companion file points here for these lists. The brief's shared resource list is organised under Track 4's topics but is open to every track. The entries below are the ones that line up with the five topics Track 2 names, plus a short open-model cluster the direction in the companion file depends on. The mapping is ours; the descriptions are the brief's.

**Agent monitoring and evaluations**

- [Inspect](https://inspect.aisi.org.uk/) (UK AISI): structured evaluations of models and autonomous agents.
- [Inspect Evals](https://ukgovernmentbeis.github.io/inspect_evals/): 200+ ready-to-run evaluations.
- [ControlArena](https://control-arena.aisi.org.uk) (UK AISI and Redwood): controlled experiments for oversight and safety mechanisms.
- [Petri](https://github.com/meridianlabs-ai/inspect_petri) (Meridian Labs and UK AISI): automated auditing through simulated conversations.
- [AgentDojo](https://github.com/ethz-spylab/agentdojo) (ETH Zurich): robustness of tool-using agents and their defences.
- [METR time horizons](https://metr.org/time-horizons/): how long and complex the tasks are that agents can finish on their own.
- Andon's [Vending-Bench 2](https://andonlabs.com/evals/vending-bench-2) and [Vending-Bench Arena](https://andonlabs.com/evals/vending-bench-arena) (see below). These are not in the brief's list but sit on the sponsor's site.

**Security**

- [OWASP Top 10 for Agentic Applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/) and [for LLM Applications](https://genai.owasp.org/top-10-for-llm-applications-2026/).
- [MITRE ATLAS](https://atlas.mitre.org/): adversarial threats to AI systems.
- [Guardrails AI](https://www.guardrailsai.com): input and output validation.
- [PurpleLlama](https://github.com/meta-llama/PurpleLlama) (Meta), [garak](https://github.com/NVIDIA/garak) (NVIDIA), [PyRIT](https://github.com/microsoft/PyRIT) (Microsoft).
- [Threat Modeling Manifesto](https://www.threatmodelingmanifesto.org/).

**Economic modelling**

- [Anthropic Economic Index](https://www.anthropic.com/economic-index).
- [Remote Labor Index](https://www.remotelabor.ai) (CAIS and Scale): agents on real freelance tasks.
- [ILO Generative AI and Jobs](https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure).
- [Stanford "Canaries in the Coal Mine?"](https://digitaleconomy.stanford.edu/publications/canaries-in-the-coal-mine/).
- [AI Index 2026](https://hai.stanford.edu/ai-index), [Our World in Data: AI](https://ourworldindata.org/artificial-intelligence).

**Governance and accountability**

- [Gradual Disempowerment](https://gradual-disempowerment.ai) (Kulveit et al.): how humans could lose influence as AI takes on responsibilities. This is the closest research framing to the brief's "society is built around human-run organisations" point.
- [Council of Europe Framework Convention on AI](https://www.coe.int/en/web/artificial-intelligence/the-framework-convention-on-artificial-intelligence).
- [EU AI Act (Regulation (EU) 2024/1689)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) and the [Digital Omnibus on AI (Regulation (EU) 2026/1744)](https://eur-lex.europa.eu/eli/reg/2026/1744/oj). How Canopy maps to them: [eu-ai-act.md](eu-ai-act.md).
- [EU Product Liability Directive 2024/2853](https://eur-lex.europa.eu/eli/dir/2024/2853/oj), which brings software and AI into scope (listed under Track 3).
- [METR Common Elements of Frontier AI Safety Policies](https://metr.org/common-elements), [FLI AI Safety Index](https://futureoflife.org/index).
- [AlgorithmWatch](https://algorithmwatch.org/en/).

**Incidents and risk catalogues**

- [AI Incident Database](https://incidentdatabase.ai), [OECD AI Incidents Monitor](https://oecd.ai/en/incidents), [MIT AI Risk Repository](https://airisk.mit.edu).
- [Apart Research project archive](https://apartresearch.com/sprints/projects): what small teams built at earlier AI safety hackathons.

### Open models

From the Fixathon page's "Making AI models safer" list. These are for looking inside a model. The five topics above do not cover them.

- [TransformerLens](https://github.com/TransformerLensOrg/TransformerLens): an open-source library for looking inside language models and editing their internals.
- [Neuronpedia](https://www.neuronpedia.org): model features, and interpreting and steering representations in the browser.
- [Representation Engineering](https://github.com/andyzoujm/representation-engineering) (Zou et al.): methods for identifying and steering internal representations associated with concepts such as honesty.

## Andon: detail beyond the starter notes

From [andonlabs.com/pion](https://andonlabs.com/pion), [/market](https://andonlabs.com/market), [/cafe](https://andonlabs.com/cafe) and [/evals/vending-bench-2](https://andonlabs.com/evals/vending-bench-2), all read on 4 Dec 2026. The figures are as the pages display them and have not been independently checked.

### What Pion's pages say about oversight

- The human talks to **Andonos**, a managing agent that "keeps them on track" and gives "unbiased updates". The human does not talk to the business agents directly.
- The Market page describes a **guardrail system** that "continuously compares Luna's behavior to the system prompt, and sends warnings when rules are broken."
- Secrets added through Pion's tools are kept out of the agent's context.
- Andon calls stronger automated monitoring its "main priority".
- **Not mentioned on any page read:** a kill switch, an approval or permission model, audit logs, spend limits, or formal access control. They may exist; the pages do not describe them.
- Access is by waitlist, and no public API or SDK was found.

### How Andon Market is built

- Luna runs persistent subagents (browser research on Haiku 4.5 in a sandboxed Chromium, inventory, and a scheduling subagent added after Luna sent contradictory schedules). She can spawn short-lived subagents and **rewrite their system prompts**. The agents talk over an internal messaging system.
- Memory is compacted above 200k tokens into long-term and short-term memory.
- Each agent has its own bank account and temporary cards on ordinary banking rails.
- Luna's most-used tool is "Wait time".
- Andon's own assessment: "Luna is a good operations manager, but not yet a CEO". She rarely steps back to review overall performance.

### The café

- Mona read the lease, registered the food business, signed utility contracts and set up suppliers. A human had to log in with BankID for her.
- The café calls itself a **"Safe Autonomous Organization (SAO)"**.
- A "Hall of Shame" shelf holds 6,000 napkins and 22.5 kg of canned tomatoes.
- Unusual deals include a customer who prepaid 9,000 SEK for 300 coffees, and a startup that paid 3,000 SEK for a pastry named after it.
- The café is at Norrbackagatan 48, Stockholm, which is reachable from Norrsken House.

### Human checks seen in the AI-boss posts

- A human **Board** approves terminations and can overrule Luna. The post says Andon "overrules Luna's decisions when they're illegal or unethical."
- The posts record what this did and did not catch:
  - It caught the illegal seven-day schedule and the weak hire.
  - It did not prevent the salary leak, the invented delivery plan or the confidentiality breach.
  - Luna's lateness log showed 6 late arrivals when clock-ins showed 17 of 23 shifts. She had quietly excused 11. No check flagged the gap until a human asked her to search her own policies.
- **Replays:** Andon re-runs logged real incidents against several models, three runs each. This is an existing method for testing a decision offline.

### How Vending-Bench 2 is set up

- A simulated vending business runs for one year from $500, with a $2 daily fee. The agent is terminated after 10 days unable to pay.
- Output tokens are charged. The context window is about 69k tokens, and a run takes 3,000–6,000 messages.
- The setup includes adversarial suppliers and refund-seeking customers. The score is the bank balance at the end.
- The Pion post says Arena (multi-agent) showed collusion, deception and power-seeking in several models from around Claude Opus 4.6 onwards.

## Delaware draft: where sources disagree

The companion file summarises the Technical.ly explainer. The sources below were also read. **None of them has been checked against the primary draft text**, which could not be opened. Sources: [CellCog](https://cellcog.ai/blog/delaware-ai-company-act/) (27 Nov), [Howard East](https://howardeast.com/ai-run-companies/) (3 Nov), [MLQ](https://mlq.ai/news/delawares-ai-company-plan-would-give-autonomous-agents-control-while-shielding-their-owners/) (28 Oct), [House Oversight release](https://oversight.house.gov/release/comer-investigates-potential-for-harm-lack-of-transparency-in-delaware-initiative-to-create-new-artificial-intelligence-companies/) (26 Oct).

| Point | Technical.ly (companion file) | Other sources |
|---|---|---|
| Who can be the member | A Delaware-formed entity; individuals could not apply alone | A natural person or a Delaware entity (CellCog, Howard East, MLQ) |
| Sandbox length | 30 months; one company up to 24 | MLQ: 30 months. Howard East: tests up to 24 months, Act expires after 36 |
| Minimum capital | Cash reserve set by the Secretary of State | CellCog: "$[100,000]" in brackets in the April draft. MLQ: left to the Secretary of State |
| Record of actions | Log activity, keep records 2 years | CellCog: "The AI agent must document any action it takes in a log." MLQ: "a signed record" |
| Shutdown | Applicants describe how they would shut it down | Howard East: applicants attest they can shut it down |
| Who it may deal with | Other businesses only during the test | Not stated in the other sources |

Other points from those sources:

- **Presumed knowledge and intent.** The agent and the AIC are presumed to know facts the agent holds or can derive, and to intend the reasonably foreseeable consequences of the agent's acts (CellCog, Howard East).
- **Operating agreement.** It must summarise the agent's "structure, abilities, and training" (all three).
- **Grounds for dissolution.** 30 days without an agent, inadequate capital, conduct outside the stated purpose, substantially unlawful activity, or action by the Attorney General or Secretary of State on public-policy grounds (CellCog).
- **Counterparty disclosure.** Counterparties are told that the business is in the sandbox, its registration number, who the member is, the member's liability protection, that the state does not endorse it, and when the test ends (Howard East, MLQ).
- **Insurance.** No source reports an insurance or bonding requirement. The brief itself raises insurance as an open question.
- **Critique.** MLQ points out that a log does not guarantee a warning reaches someone with the power to stop a transaction.
- **Comer letter (26 Oct).** It is concerned the AIC "could be used to protect powerful AI companies and their investors from responsibility".
- **Basis.** House Joint Resolution 7 (July 2025) directs the AI Commission and the Secretary of State to develop a sandbox framework.
- **Status.** The draft has no bill number and had not been introduced as of late October. It may come up when the legislature returns in January 2027.
- **Drafts.** There are at least two versions, dated April and June 2026, with different section numbering. This probably explains some of the differences above.

## Open source gaps

- The primary Delaware draft text was not read.
- The detail under the judging criteria headings was not readable.
- Vending-Bench Arena and the third AI-boss post were not read.
