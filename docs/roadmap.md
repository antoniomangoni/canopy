# Canopy: implementation roadmap

**Dated:** 5 Dec 2026
**Companion to:** [idea.md](idea.md), which says what is built. This page says how and in what order.
**Terms:** as defined in [GLOSSARY.md](../GLOSSARY.md)

The plan is for a hackathon of one to three days. The aim is the prototype that `idea.md` settles:
- an append-only, hash-chained event log;
- OTel GenAI spans as the single way in, with one converter per source;
- rule-based classification into the ontology;
- two rule-based flags;
- a graph view and an auditor view.

## Decisions

- **Two repos.**
  - `canopy` (this repo): docs, database schema and Python pipeline.
  - `canopy-app`: the frontend, built in Lovable. Lovable syncs both ways with its own repo and expects the app at that repo's root, so it gets a repo of its own and never writes to this one.
- **One shared Supabase project.** It is the only thing the two repos share. Its read views are the contract between them: [data-contract.md](data-contract.md).
- **Backend: Supabase Postgres + Python.**
  - The event log lives in Postgres.
  - Converters, classification, links and flags are Python, in `pipeline/`. The source datasets are on Hugging Face.
  - Judged links call an LLM from Python.
- **The database enforces the record.** A trigger sets each event's `seq`, `recorded_at`, `prev_hash` and `hash`, and update, delete and truncate on `events` are refused. No pipeline bug can break the chain. `verify_chain()` re-checks it in the database; `canopy verify` re-checks it independently in Python.
- **The record holds what happened; Canopy's reading of it is kept apart.** `events` is chained and never changes. Classifications (action, commitment), links and flags are derived data: they live in their own tables and can be deleted and rebuilt when the rules change.
- **Ingest is safe to re-run.** Each event carries its source span's OTel trace and span id, and the pair is unique per business.
- **The frontend only reads.** It uses the anon key, which can select from the views and nothing else. All writes come from the pipeline with the service key.
- **The frontend never waits on the backend.** `supabase/seed.sql` fills every view with a small fictional business in which both flags fire, so screens can be built before real data arrives.
- **Who builds in Lovable is open.** The UX designer may design only or also build. The contract and seed are written so either way works.

## Project structure

```
canopy/
  README.md
  GLOSSARY.md
  docs/                         idea, glossary-linked docs, this roadmap, data contract
  supabase/
    config.jsonc                Supabase CLI project
    migrations/
      …_event_log.sql           tables, hash-chain trigger, append-only guard, verify_chain()
      …_read_views.sql          views the frontend reads, RLS, grants
    seed.sql                    Harbour Café: 20 events, two flags
    tests/canopy_test.sql       pgTAP checks of the record's guarantees (supabase test db)
  pipeline/                     Python (uv), package `canopy`
    canopy/
      spans.py                  OTel GenAI span model: the single way in
      converters/               one per source: coffeebench.py, agent_town.py
      ingest.py                 spans → events
      ontology.py               rules: event → action and commitment
      links.py                  derived links; judged links via LLM, labelled
      flags/                    one module per flag rule
      verify.py                 auditor check
      cli.py                    canopy convert | ingest | classify | link | flag | verify
    tests/
  data/                         raw downloads, gitignored
```

## Phases

| Phase | When | Backend (this repo) | Frontend (canopy-app) | Done when |
|---|---|---|---|---|
| 0. Structure and contract | first half-day | Scaffold, migrations, seed, data contract. **Done 5 Dec**. Also done 5 Dec: canonical event hash, `canopy verify` (Python re-walk, pinned and cited heads), reviews through `review()`, cross-business checks | UX sketches four screens: owner's first screen, flag detail, trace, graph. Lovable project connected to Supabase | Lovable shows the seed flags |
| 1. First real data | rest of day 1 | CoffeeBench converter → spans → ingest. Load 2–3 runs, including one KPI-pressure run. Golden-fixture tests for the converter: a small committed input and its expected spans, compared exactly | Trace view and flag list, on seed data | Real CoffeeBench events visible in the app |
| **Checkpoint** | end of day 1 | Pick the target incidents and the second flag rule from what the data actually contains. Candidates beside `unfollowed_commitment`: `unsettled_tool_call` (a call with no result) and `repeated_action` (the same tool call with the same arguments, repeated) | — | Decision written into idea.md, out of "Parked" |
| 2. Classify and flag | day 2 | `ontology.py` rules; derived links (shared ids); flag 1, unsourced action; flag 2. `canopy verify` also re-runs the rules and reports stored classifications and flags that differ: derived data is recomputed, never trusted | Flag detail: linked events, derived vs judged clearly marked | Both flags fire on real data, with tests |
| 3. Graph and auditor | days 2–3 | Judged links via LLM, with rationale and evidence (they show as suggested until reviewed). A tamper demo: edit an event, then re-chain, and show what catches each step (`verify_chain()`, then only `heads_ok` and `canopy verify --head`) | Graph view; auditor view (chain status, read-only record) | The demo script runs end to end |
| Stretch | if time | Agent Town converter (input provenance); generated Magentic Marketplace traces with injected incidents | Owner's first screen polish | — |

Sources and their order follow [track-2-demo-data.md](track-2-demo-data.md).

## Working rules

- Change the contract only through a new migration plus an edit to [data-contract.md](data-contract.md), in one commit. Tell whoever is building in Lovable.
- Never edit an applied migration; add a new one. Until the hosted Supabase project exists, nothing shared has applied them, so they were edited in place once (5 Dec); from then on this rule holds.
- Run `supabase test db` after any schema change.
- Run `supabase db reset` after pulling schema changes. It re-applies the migrations and the seed.
- Converters emit `canopy.spans.Span` and nothing else. Ingest reads only spans.
- Every judged link carries a rationale and its evidence events. The database refuses one without them.
- Run `uv run canopy verify` against the local stack after changing how events are written. If `canopy_event_hash()` changes, change `canopy.verify.event_hash` in the same commit and re-dump `pipeline/tests/fixtures/seed_events.json`.
- Before using any dataset, read its entry in "Data-use cautions" in [track-2-demo-data.md](track-2-demo-data.md).

## Open questions

- The second flag rule. The seed uses `unfollowed_commitment` as a placeholder.
- The target incidents for the demo.
- The owner's first screen.
- Who builds in Lovable.
- Hosted Supabase project: who creates it, and in which account.
- ~~Flag triage.~~ Settled 5 Dec: `review()` adds an append-only review; `v_flags.status` shows the latest. `flags.status` is no longer written. Reviewers are self-declared until there is sign-in. Reviews name flags and links by id; if those are deleted and rebuilt, their reviews are orphaned.
- `agents` and `parties` can still be edited and are outside the chain. Changing a party's kind changes what counts as an outside origin.
- Anchoring. A database superuser could rewrite the whole chain consistently. Partly addressed 5 Dec: flags, links and reviews pin the head they saw (`v_chain_status.heads_ok`), and `canopy verify --head HASH` checks a head noted outside the database. A superuser can still rewrite the pinned heads too, so only a head kept outside the database is a real anchor. Publishing one per day is the vision.
