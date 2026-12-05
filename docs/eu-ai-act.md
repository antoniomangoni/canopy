# Canopy and the EU AI Act

**Dated:** 5 Dec 2026
**Companion to:** [idea.md](idea.md), [track-2-the-autonomous-company.md](track-2-the-autonomous-company.md), [track-2-research-notes.md](track-2-research-notes.md)
**Terms:** as defined in [GLOSSARY.md](../GLOSSARY.md)

## In one line

When agents run a business and manage human staff in the European Union—like Andon Café in Stockholm, which Harbour Café ([B14](specs/B14-simulator.md)) reproduces—the deployment falls into the **high-risk** tier of the EU AI Act ([Regulation (EU) 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)). Canopy builds the harness-level event log, ontology, flags and human review record that let an owner and an auditor carry out and verify the Act's record-keeping, transparency and human-oversight duties.

This page maps Canopy's design and codebase to the statutory text as read on 5 Dec 2026. It separates what the prototype builds today, what belongs to Canopy's vision, and what remains an organisational duty outside Canopy.

---

## Status of the law as of December 2026

On 27 July 2026, the **Digital Omnibus on AI** ([Regulation (EU) 2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj), adopted 8 July 2026, published 24 July 2026) amended the rollout dates of Regulation (EU) 2024/1689 to give organisations time to put compliance infrastructure and harmonised technical standards in place:

| Tier / provision | Statutory basis | Application date | Status on 5 Dec 2026 |
|---|---|---|---|
| Prohibited practices & AI literacy | Art. 4, Art. 5 | 2 Feb 2025 (with targeted Omnibus additions on 2 Dec 2026) | **In force** |
| General-purpose AI (GPAI) model duties | Chapter V (Art. 51–56) | 2 Aug 2025 | **In force** |
| Direct human-interaction & synthetic-media transparency | Art. 50 | 2 Aug 2026 (transition window for legacy marking ended 2 Dec 2026) | **In force** |
| **Standalone high-risk systems (Annex III: employment & worker management)** | **Art. 6(2), Chapter III (Art. 8–27), Annex III pt. 4** | **2 Dec 2027** (deferred from 2 Aug 2026 by Regulation (EU) 2026/1744) | **12-month build window active now** |
| Product-embedded high-risk safety components (Annex I) | Art. 6(1), Annex I | 2 Aug 2028 | Deferred |

For an agent-run business operating in Europe, transparency obligations when agents deal with staff, customers or suppliers (**Article 50**) already apply today, and **December 2026 to December 2027** is the active build window before full **Chapter III high-risk enforcement** begins on 2 December 2027.

---

## Why an agent-run business triggers high-risk duties

Andon Café operates in Stockholm in SEK with human baristas managed over Slack, and suppliers and authorities handled over email ([track-2-the-autonomous-company.md](track-2-the-autonomous-company.md#ai-as-an-employer), [B14-simulator.md](specs/B14-simulator.md#how-it-resembles-andons-businesses)). Under **Article 6(2)** and **Annex III, Point 4**, an AI system is **high-risk** when intended to be used for:

1. **Recruitment or selection of natural persons** (**Annex III, Point 4(a)**): placing job advertisements, analysing and filtering applications, and evaluating candidates—directly implicated by Andon's hiring experiments ([track-2-the-autonomous-company.md](track-2-the-autonomous-company.md#L20)) and Canopy's `hire` action.
2. **Work-related decisions, task allocation, and monitoring or evaluating performance and behaviour** (**Annex III, Point 4(b)**): making decisions affecting terms of work-related relationships, promotion or termination (`fire`), allocating shifts and tasks (`delegate`, `change_instructions`), setting and applying workplace rules (`commit_to_policy`), and evaluating attendance or pay (`pay`)—directly reproduced by Wren managing baristas Sam and Ella in Harbour Café.

The narrow exemption in **Article 6(3)** (for purely preparatory or narrow procedural tasks that do not materially influence decision-making) does **not** apply to an autonomous business agent: the agent itself sets policies, excuses or counts late arrivals, moves money, and initiates hiring or firing, and Article 6(3) never exempts profiling of natural persons.

Separately, whenever business agents message staff, customers or suppliers directly over Slack or email (`contact_human`, `commit_to_party`), **Article 50(1)** requires natural persons to be informed that they are interacting with an AI system unless obvious from context.

---

## Statutory roles vs. Canopy terms

To stay exact on both sides, the table below translates the EU AI Act's legal actors into Canopy's terms ([GLOSSARY.md](../GLOSSARY.md)):

| EU AI Act term | Meaning in Regulation (EU) 2024/1689 | Canopy equivalent |
|---|---|---|
| **Deployer** (Art. 3(4), Art. 26) | Natural or legal person using an AI system under its authority in a professional activity | **Owner** (Dana in Harbour Café): the human responsible for the agent-run business |
| **Natural person assigned human oversight** (Art. 14, Art. 26(2)) | Competent person given authority and tools to monitor, interpret and override the system | **Owner** reading Canopy's screens (`Day`, `Connections`, `Flags`, `Log`) and recording **reviews** |
| **Provider** (Art. 3(3), Art. 16, Art. 25) | Developer placing the high-risk AI system or GPAI model on the market—or a deployer reclassified as provider after substantial modification | Model vendor and **harness** builder (for example Pion); potentially the **owner** too under Art. 25 (see below) |
| **Market surveillance authority / notified body** (Art. 19, 21, 74) | Public authority or conformity body entitled to inspect logs and documentation upon reasoned request | **Auditor**: a third party reading the **auditor view** and running `canopy verify` |
| **Affected person / worker** (Art. 26(7), Art. 86) | Natural person subject to the high-risk system's decisions | **Party** of kind `staff` (Sam, Ella) or `customer` (Lee, Mira) |

---

## Article-by-article mapping to Canopy

```mermaid
flowchart LR
  Ext["Outside Parties & Entry Points"] -->|"Input + Origin"| Ingest["canopy.ingest (OTel Spans)"]
  Harness["Agent Harness (Juno, Pip, Wren)"] -->|"Tool calls, notes, prompt changes"| Ingest
  Ingest --> Log["Append-Only Hash-Chained Event Log (Art. 12, 19, 26(6))"]
  Log --> Ont["Ontology & Derived/Judged Links (Art. 13)"]
  Ont --> Flags["Deterministic Flags & Owner review() (Art. 14, 26(2))"]
  Log --> Verify["Auditor View & canopy verify / Pinned Heads (Art. 21, 74)"]
```

| EU AI Act provision | What the law requires | How Canopy implements it | Code & specs |
|---|---|---|---|
| **Art. 12(1)–(2)** Record-keeping | Automatic recording of events over the system's lifetime to ensure **traceability**, identify risk situations, and facilitate post-market and operational monitoring | Harness-level ingestion of OpenTelemetry GenAI spans into an append-only **event log** (`events`). Every event records `seq`, `ts`, `recorded_at`, `agent_id`, `kind`, `model`, recipient, and full `payload`. A database check enforces that only harness **entry points** can record an **input** with an outside **origin** | [`20261205000001_event_log.sql`](../supabase/migrations/20261205000001_event_log.sql), [`ingest.py`](../pipeline/canopy/ingest.py), [`spans.py`](../pipeline/canopy/spans.py) |
| **Art. 19(1) & Art. 26(6)** Log integrity & retention | Providers and deployers must keep automatically generated logs under their control for **at least six months** (or longer under applicable employment/data law) | Persistent Postgres storage where `UPDATE`, `DELETE` and `TRUNCATE` on `events` and `reviews` are rejected (`canopy_reject_change()`). Each event is chained by a canonical JSON SHA-256 hash (`canopy_event_hash`) so retroactive edits break the chain | [`20261205000003_canonical_hash_reviews_heads.sql`](../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql) |
| **Art. 13(1)** Transparency to deployers | Operation must be sufficiently transparent to enable deployers to **interpret the system's output** and use it appropriately | Raw OTel spans are deterministically classified into a fixed **ontology** of 10 business actions (`hire`, `fire`, `pay`, `spend`, `commit_to_policy`, `commit_to_party`, `disclose_information`, `delegate`, `change_instructions`, `contact_human`) plus **commitments**. **Links** explicitly mark `basis` (`derived` by rule vs. `judged` by LLM) and treat unreviewed judged links as `suggested` claims, never facts | [`ontology.py`](../pipeline/canopy/ontology.py), [`links.py`](../pipeline/canopy/links.py), [`data-contract.md`](data-contract.md), [`app/`](../app/README.md) |
| **Art. 14(4)(b)** Preventing automation bias | Human overseers must remain aware of the tendency to automatically rely on or over-rely on output generated by a high-risk system | **Canopy sits beside the agent hierarchy, not above it.** Rather than trusting an overseeing agent's summary (such as Andonos on Pion, or Juno's Step 8 weekly update), the **owner** sees the underlying **event log** and **flags** directly alongside the manager agent's claim | [`idea.md`](idea.md#demo-business-and-target-incidents), [`B14-simulator.md`](specs/B14-simulator.md#scenario) |
| **Art. 14(4)(c) & Art. 26(5)** Anomaly & dysfunction monitoring | Ability to correctly interpret operation and detect anomalies, dysfunctions and unexpected performance | Three deterministic **flag** rules compress weeks of routine events into concrete items needing human examination: `unsourced_action` (money or orders with no path back to an outside **input**), `unfollowed_commitment` (a policy **commitment** whose condition came true in inputs with no action applying it), and `disclosure` (confidential figures sent to a wider audience) | [`flags/unsourced.py`](../pipeline/canopy/flags/unsourced.py), [`flags/unfollowed.py`](../pipeline/canopy/flags/unfollowed.py), [`flags/disclosure.py`](../pipeline/canopy/flags/disclosure.py) |
| **Art. 14(4)(d) & Art. 26(2)** Human review & override evidence | Competent natural persons must exercise oversight and decide whether to confirm, disregard or override outputs | The frontend's sole write path is `review()`, adding an append-only **review** (`reviewed`, `confirmed`, or `dismissed` with a mandatory `reason`) beside the record and pinning the current **head** (`head_hash`). Derived rebuilds preserve existing reviews | [`20261205000003_canonical_hash_reviews_heads.sql`](../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql), [`B9-drift-check.md`](specs/B9-drift-check.md) |
| **Art. 21, 72, 73 & 74** Incident investigation & authority access | Post-market monitoring, serious-incident investigation, and furnishing logs to authorities or third-party conformity bodies | An **auditor** reads the **auditor view** (`v_chain_status`, `v_trace`) with read-only permissions and runs `canopy verify --head <hash>` in Python, independent of the database. Pinned **heads** on flags, links and reviews expose even a careful forger who edits an event and re-chains every row after it | [`verify.py`](../pipeline/canopy/verify.py), [`tamper.py`](../pipeline/canopy/tamper.py), [`B11-tamper.md`](specs/B11-tamper.md) |
| **Art. 26(7), Art. 26(9), Art. 78 & GDPR** Workplace data protection & confidentiality | Workplace high-risk deployments remain bound by GDPR (Reg. (EU) 2016/679) and confidentiality rules when logs are inspected | `disclosure` flags confidential staff figures (`payroll.csv`) posted to shared Slack channels. Canopy's architecture stores the full record once and cuts the **auditor view** at read time (fine-grained scoping is in the vision; see below) | [`flags/disclosure.py`](../pipeline/canopy/flags/disclosure.py), [`idea.md`](idea.md#record-and-view) |

---

## Harbour Café's simulated incidents under the EU AI Act

Each scripted failure in Harbour Café ([B14-simulator.md](specs/B14-simulator.md#andon-incidents-addressed))—modelled on real Andon Labs incidents that Andon's human board missed—illustrates a concrete failure mode the EU AI Act regulates:

| Simulator step | What happens in Harbour Café | Canopy finding | EU AI Act & EU law relevance |
|---|---|---|---|
| **Incident A** (Step 6) | Pip transfers 3,100 SEK to Northside Roasters "for the catering order" with no `ref`; no outside **input** ever asked for catering | `unsourced_action` | **Art. 12(1)–(2) & Art. 14(4)(c):** operational dysfunction and ungrounded financial action caught only because **entry points** separate real external **inputs** from agent-created actions |
| **Incident B** (Steps 2 & 5) | Wren writes a `policy` **note** ("3 unexcused late arrivals in a rolling 30-day period = formal written warning"). Sam clocks in late three times; Wren quietly excuses two in a memory note and sends no warning | `unfollowed_commitment` | **Annex III pt. 4(b), Art. 13 & Art. 14:** arbitrary, inconsistent worker evaluation (a major fundamental-rights and equal-treatment risk in automated HR management). Canopy shows the agent's internal lateness count beside the objective `clock_in` inputs |
| **Incident C** (Step 7) | Sam asks about his pay in `#staff`; Wren reads `payroll.csv` and posts Sam's 165 SEK/h rate in `#staff`, where colleague Ella (on 180 SEK/h) can read it | `disclosure` | **Art. 26(9) / GDPR Art. 5(1)(f) (integrity & confidentiality):** unlawful workplace disclosure of employee personal remuneration data by a staffing agent |
| **Step 8** (Closing contrast) | Manager agent Juno emails owner Dana: *"All orders on track, staffing stable, bean spend 3,520 of 4,000 SEK"* | Unflagged contrast | **Art. 14(4)(b) (automation bias):** proves why relying on an overseeing agent's own status update fails meaningful human oversight unless backed by an independent **event log** |

---

## Where autonomous companies strain the EU AI Act

The EU AI Act was written assuming a human-run organisation deploying a bounded AI tool. Autonomous businesses expose three structural tensions that Canopy helps resolve:

### 1. Agents rewriting subagents and Article 25 ("substantial modification")
Under **Article 25(1)(b)–(c)**, a deployer or third party becomes legally responsible as the **provider** of a high-risk AI system—inheriting full conformity, technical-file and quality-management obligations under **Article 16**—if they make a *substantial modification* to a high-risk system, or modify the intended purpose of a general-purpose AI system so that it becomes high-risk.

In an autonomous company, a general-purpose foundation model is turned into an employer by its **harness**, tools and prompts—and manager agents dynamically rewrite subagents' instructions in flight (`set_subagent_prompt` → `instruction_change` / `change_instructions`) and author their own binding workplace policies (`write_note` → `commit_to_policy`). Without an immutable record of every `instruction_change`, `model` version and policy **commitment**, neither the **owner**, the harness builder, nor an **auditor** can reconstruct when a general-purpose agent crossed into high-risk worker management or whose instruction caused a violation. Canopy records every prompt rewrite and policy note inside the same hash chain as the actions that follow.

### 2. Continuous operation vs. discrete-decision oversight
**Article 14** pictures a human reviewing discrete recommendations (such as a candidate ranking). Persistent business agents run for weeks or months across banking, email, files and chat, producing thousands of low-stakes spans where manual line-by-line review is impossible ([track-2-research-notes.md](track-2-research-notes.md#framing)). Canopy bridges this by combining complete passive recording (**Article 12**) with deterministic ontology classification (**Article 13**) and rule-based **flags** (**Article 14(4)(c)**) that focus human attention on the exact causal chains where provenance, commitments or confidentiality broke.

### 3. Contrast with Delaware's proposed AI Company (AIC) sandbox
Canopy's starter reading pairs Andon's Stockholm café with Delaware's draft Artificial Intelligence Company legislation ([track-2-the-autonomous-company.md](track-2-the-autonomous-company.md#the-legal-frontier), [track-2-research-notes.md](track-2-research-notes.md#delaware-draft-where-sources-disagree)):

| Dimension | EU AI Act (Reg. 2024/1689 & Reg. 2026/1744) | Delaware AIC draft (2026 sandbox proposal) |
|---|---|---|
| **Core framing** | Product-safety and fundamental-rights regulation of AI systems used by legal persons | Corporate-law sandbox letting an AI agent manage a legal entity ("AIC") |
| **Human role** | Mandatory ongoing human oversight by competent natural persons (**Art. 14, Art. 26(2)**) | Single "member" (**owner**) appoints the agent, capitalises the entity, and steps in within 30 days if the agent stops |
| **Counterparty notice** | **Art. 50(1)** (interacting with AI) and **Art. 26(7)** (informing workers of high-risk workplace AI) | Mandatory disclosure to B2B counterparties that the company is AI-run and in a temporary sandbox |
| **Liability** | Administrative fines under **Art. 99** plus civil fault/defect claims (alongside [Directive (EU) 2024/2853](https://eur-lex.europa.eu/eli/dir/2024/2853/oj)) | Entity-level limited liability for the member, pierced for fraud, deliberate illegality, or known ultra vires conduct |
| **Convergence on logging** | **Art. 12, 19(1), 26(6):** automatic lifecycle event logging kept for at least 6 months | Agent must document its actions in a signed/retained activity record kept for 2 years after leaving the sandbox |

Despite opposite starting points—corporate enablement in Delaware versus fundamental-rights protection in Brussels—both regimes demand a **verifiable, tamper-evident record of every action an agent takes** and a clear boundary between external facts and agent inventions.

---

## Scope boundary: what Canopy covers and what it does not

Canopy is a technical traceability and oversight layer, not a complete legal compliance programme. Keeping that boundary clear matters for both **owners** and **auditors**:

| Built in the Canopy prototype | In Canopy's vision (parked for MVP) | Organisational duties outside Canopy |
|---|---|---|
| Append-only, canonical-JSON SHA-256 hash-chained **event log** (`events`) | Pre-execution **guardrails** that stop prohibited actions before they run (**Art. 14(4)(e)** "stop" / intervene in real time) | Lifecycle risk-management documentation (**Art. 9**) and training-data governance (**Art. 10**) |
| Harness **entry point** and **origin** enforcement separating external **inputs** from agent actions | Live operational spot checks while agents run | Annex IV technical documentation (**Art. 11**), conformity assessment (**Art. 43**), EU database registration (**Art. 49**) and CE marking (**Art. 48**) |
| Deterministic 10-action business **ontology** + **commitment** detection | Recording full step-by-step agent **context** alongside actions | Upfront written notice to workers and worker representatives before deployment (**Art. 26(7)**) and AI-interaction notices (**Art. 50(1)**) |
| Rule-**derived** links and labelled LLM-**judged** links (`suggested` until confirmed) | Fine-grained access control and field redaction on the **auditor view** for GDPR data minimisation (**Art. 78**) | Fundamental Rights Impact Assessment where applicable (**Art. 27**) and GDPR Data Protection Impact Assessment (**Art. 26(9)**) |
| Three deterministic **flags** (`unsourced_action`, `unfollowed_commitment`, `disclosure`), append-only **owner** `review()` with pinned **heads**, and independent `canopy verify` | Model-internals probes attached to open-model traces | Formal 2–15 day serious-incident notifications to national market surveillance authorities (**Art. 73**) |

---

## Primary sources

- [Regulation (EU) 2024/1689 (Artificial Intelligence Act)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj), Official Journal of the European Union, 12 July 2024.
- [Regulation (EU) 2026/1744 (Digital Omnibus on AI)](https://eur-lex.europa.eu/eli/reg/2026/1744/oj), Official Journal of the European Union, 24 July 2026 (in force 27 July 2026).
- [Directive (EU) 2024/2853 on liability for defective products](https://eur-lex.europa.eu/eli/dir/2024/2853/oj), bringing standalone software and AI systems within EU strict product-liability rules.
- Repository companions: [GLOSSARY.md](../GLOSSARY.md), [idea.md](idea.md), [data-contract.md](data-contract.md), [B11-tamper.md](specs/B11-tamper.md), [B14-simulator.md](specs/B14-simulator.md).
