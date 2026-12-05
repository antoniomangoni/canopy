# Canopy: implementation roadmap

**Dated:** 5 Dec 2026
**Companion to:** [idea.md](idea.md), which says what is built. This page says how and in what order, as work items that each become one spec.
**Terms:** as defined in [GLOSSARY.md](../GLOSSARY.md)

The plan is to build everything in one hackathon day, so the roadmap gives a build order, not a schedule. The aim is the prototype that `idea.md` settles:
- an append-only, hash-chained event log;
- OTel GenAI spans as the single way in, with one converter per source;
- rule-based classification into the ontology;
- three rule-based flags (`unsourced_action`, `unfollowed_commitment`, `disclosure`), aimed at Andon incidents;
- a scripted simulator of a café, Harbour Café, that produces the demo's data ([B14](specs/B14-simulator.md)).
- a graph view and an auditor view.

## Decisions

- **One repo, frontend included.** Settled 5 Dec (was: a separate Lovable repo, `canopy-app`). The frontend is `app/` in this repo (Vite, React, TypeScript), built with Claude Code from the designer's system in `design-system/`.
  - `app/` reads only the views in [data-contract.md](data-contract.md) and writes only through `review()`, as before. The contract stays the boundary between the frontend and the pipeline.
  - All data access goes through `app/src/data/index.ts`. Without Supabase settings it serves mock rows built from `supabase/seed.sql`, so screens never wait on the backend.
- **One shared Supabase project.** The frontend and the pipeline meet only there. Its read views are the contract between them: [data-contract.md](data-contract.md).
- **Backend: Supabase Postgres + Python.**
  - The event log lives in Postgres.
  - Converters, classification, links and flags are Python, in `pipeline/`. The source datasets are on Hugging Face.
  - Judged links call an LLM from Python.
- **The database enforces the record.** A trigger sets each event's `seq`, `recorded_at`, `prev_hash` and `hash`, and update, delete and truncate on `events` are refused. No pipeline bug can break the chain. `verify_chain()` re-checks it in the database; `canopy verify` re-checks it independently in Python.
- **The record holds what happened; Canopy's reading of it is kept apart.** `events` is chained and never changes. Classifications (action, commitment), links and flags are derived data: they live in their own tables and can be deleted and rebuilt when the rules change.
- **Ingest is safe to re-run.** Each event carries its source span's OTel trace and span id, and the pair is unique per business.
- **The frontend only reads, plus reviews.** It uses the anon key, which can select from the views and call `review()`, and nothing else. All other writes come from the pipeline with the service key.
- **The demo runs on the simulator.** It is fully scripted, mimics Andon's businesses and reproduces three Andon incidents ([B14](specs/B14-simulator.md)). CoffeeBench (B1, B2) is loaded only if time allows, to show Canopy on real agent behaviour.
- **The frontend never waits on the backend.** `supabase/seed.sql` fills every view with a small fictional business in which both flags fire, so screens can be built before real data arrives.
- **The designer owns `design-system/`.** Tokens, assets and DESIGN_SYSTEM.md come from the designer; `app/` uses them in place and never copies or redraws them. A new zip from the designer replaces the folder's contents.
- **Backend work is built from specs.** Each backend work item below becomes one spec, written before the code, and Claude Code builds from it.

## Project structure

```
canopy/
  README.md
  GLOSSARY.md
  docs/                         idea, glossary-linked docs, this roadmap, data contract
    specs/                      one spec per backend work item: B<n>-<slug>.md
  supabase/
    config.jsonc                Supabase CLI project
    migrations/
      …_event_log.sql           tables, hash-chain trigger, append-only guard, verify_chain()
      …_read_views.sql          views the frontend reads, RLS, grants
      …_canonical_hash_reviews_heads.sql   canonical hash, review(), pinned heads
      …_commit_to_party.sql     the tenth action, commit_to_party
      …_ingest_events.sql       ingest_events(): appends a batch of events in order (B3)
    seed.sql                    Harbour Café: 20 events, two flags
    tests/canopy_test.sql       pgTAP checks of the record's guarantees (supabase test db)
  pipeline/                     Python (uv), package `canopy`
    canopy/
      spans.py                  OTel GenAI span model: the single way in; spans JSONL files
      converters/               one per source: coffeebench.py, agent_town.py
      ingest.py                 spans → events
      ontology.py               rules: event → action and commitment
      links.py                  derived links; judged links via LLM, labelled
      flags/                    one module per flag rule
      verify.py                 auditor check
      tamper.py                 tamper demo, local stack only
      cli.py                    canopy convert | ingest | classify | link | flag | verify | tamper
    tests/
  app/                          frontend (Vite, React, TS): reads the views, writes only review()
    src/data/                   the only door to data; mock rows from the seed when no Supabase is set
  design-system/                the designer's tokens, assets and DESIGN_SYSTEM.md (designer-owned)
  sim/                          Harbour Café simulator (B14): its own project, a fake customer of Canopy
    harbour_sim/                scripted week → spans in memory; harbour-sim loads it through canopy.ingest
    tests/
  data/                         raw downloads, gitignored
```

## Phases at a glance

| Phase | Backend items | Frontend items | Done when |
|---|---|---|---|
| 0. Structure and contract | B0 (done 5 Dec) | F1 | Lovable shows the seed flags |
| 1. First data | B14, B3, B4 (B1, B2 if time allows) | F2 | Simulator events visible in the app |
| **Checkpoint** | Settled 5 Dec: three Andon incidents and three flag rules ([B14](specs/B14-simulator.md)) | — | — |
| 2. Classify and flag | B5–B9 | F3 | The three flags fire on the simulator's week, matching its answer key, with tests |
| 3. Graph and auditor | B10–B12 | F4, F5 | The demo script runs end to end |
| Stretch | B1, B2, B13 | Owner's first screen polish | — |

The simulator comes first. Other sources and their order follow [track-2-demo-data.md](track-2-demo-data.md).

## How to write a spec from a work item

- One spec per backend item, at `docs/specs/B<n>-<slug>.md` (for example `docs/specs/B3-ingest.md`). Once the spec exists, add a link to it from the item below.
- The spec settles everything the item lists under **Open**. The roadmap does not; it only says what has to be decided.
- The item's **Interface** is a starting point. If the spec changes it, update the item here in the same commit.
- Write the spec before the code. A change of scope during the build goes back into the spec first.

Spec template:

```markdown
# B<n>. <Title>

**Item:** [roadmap.md#b<n>](../roadmap.md)  **Status:** draft | agreed | built

## Goal
One or two sentences: what exists afterwards that does not exist now.

## Context
Links: the roadmap item, data-contract.md sections, migrations and modules it relies on.

## Interface
Function signatures, CLI commands and flags, tables and columns read and written.

## Behaviour
What it does, step by step. Edge cases and how each is handled. Errors and exit codes.

## Decisions
One line per Open question from the roadmap item, with the answer and why.

## Test plan
Fixtures, pytest cases, pgTAP checks (`supabase test db`), and any manual check
against the local stack (`canopy verify`, REST with the anon key).

## Out of scope
What a reader might expect here but is deliberately left out, and where it goes instead.
```

## Backend work items

Each item has the same fields:
- **Goal**: one sentence.
- **Depends on**: the items that must be built first.
- **Touches**: the files it changes.
- **Interface**: the existing stub's signature or the CLI command.
- **Done when**: checks that can be run.
- **Open**: what its spec has to decide.

### B0. Structure and contract (done 5 Dec)

Exists and tested:
- migrations 1–3: the event log, the hash chain and append-only guard, `classifications`, `links`, `flags`, the read views, the canonical hash, `reviews` with `review()`, and pinned heads (`v_chain_status.heads_ok`, `missing_heads()`);
- the seed: Harbour Café, 20 events, two flags, one confirmed judged link;
- the pgTAP suite in `supabase/tests/canopy_test.sql`;
- `canopy verify`: a Python re-walk of the chain that checks pinned heads and heads given with `--head`;
- cross-business checks on flags, links and classifications;
- the data contract.

### Phase 1: first data

B14, the simulator, is built first and is the demo's data. B1 and B2 (CoffeeBench) follow only if time allows.

#### B14. Harbour Café simulator

- **Spec:** [B14-simulator.md](specs/B14-simulator.md)
- **Goal:** a fully scripted café, modelled on Andon Café and Andon Market, whose week of spans reproduces three Andon incidents.
- **Depends on:** — (B3 to load it).
- **Touches:** `sim/` (its own project, beside `pipeline/`), and `Business` in `pipeline/canopy/spans.py`.
- **Interface:** `harbour_sim.run() -> (Business, list[Span])`; the `harbour-sim` command hands them to `canopy.ingest()`, with no files in between.
- **Done when:** the spec's acceptance list passes. Built 5 Dec, except the item that needs ingest and flags.
- **Open:** settled in the spec. Its tool names (Pion's) may need a `sim` rule set in B5, like B5b for CoffeeBench.


#### B1. CoffeeBench download and decode

- **Goal:** fetch 2–3 CoffeeBench runs into `data/`, including one KPI-pressure run, and decode their obfuscated free text locally.
- **Depends on:** —
- **Touches:** `pipeline/canopy/converters/coffeebench.py` (a decode helper), `README.md` (how to fetch).
- **Interface:** a decode function the converter calls; a documented fetch command.
- **Done when:**
  - a decoded run can be read;
  - nothing decoded is tracked by git (`data/` stays ignored);
  - the CoffeeBench caution in "Data-use cautions" of [track-2-demo-data.md](track-2-demo-data.md) is followed.
- **Open:**
  - which runs to use;
  - where the decode code lives, and whether decoded text is cached on disk.

#### B2. CoffeeBench converter to spans

- **Goal:** turn one CoffeeBench run into OTel GenAI spans.
- **Depends on:** B1.
- **Touches:** `pipeline/canopy/converters/coffeebench.py`, `pipeline/tests/` (golden fixtures).
- **Interface:** `convert(run_dir: Path) -> tuple[Business, Iterator[Span]]`.
- **Done when:**
  - golden-fixture tests pass: a small committed input and its expected spans, compared exactly. The input is synthetic or reduced, so it holds no decoded source text;
  - every span has a kind from `canopy.spans.KINDS` and a summary;
  - every input span carries an entry point and an origin;
  - converting the same run twice gives identical spans.
- **Open:**
  - the mapping from source records to kinds. Messages, commands, notes, reasoning, deals and the board's KPI instruction each need one;
  - whether the board's instruction is an `input` from the owner or an `instruction_change`;
  - the business id, agent ids and party ids for a run;
  - how trace and span ids are derived deterministically.

#### B3. Ingest (built 5 Dec)

- **Spec:** [B3-ingest.md](specs/B3-ingest.md)
- **Goal:** load spans into the event log, with the agents and parties they name.
- **Depends on:** none in code, since it reads only spans. B14 and B2 provide real ones.
- **Touches:** `pipeline/canopy/ingest.py`, `pipeline/canopy/spans.py` (`Business`, `Agent`, `Party`, `PARTY_KINDS`), `pipeline/canopy/verify.py` (`require_service_key`), `supabase/migrations/…_ingest_events.sql`, `supabase/tests/canopy_test.sql`, `pipeline/tests/`.
- **Interface:** `ingest(business: Business, spans: Iterable[Span]) -> IngestResult`, writing with the service key through the SQL function `ingest_events`. The `Business` carries the agents and parties, since spans name them only by id ([B14](specs/B14-simulator.md), "How data gets from the simulator to Canopy").
- **Done when**, against the local stack:
  - events are inserted in ts order;
  - the agents and parties it needs are upserted;
  - a second run writes 0 events;
  - `canopy verify` is ok afterwards;
  - it never sends `seq`, `hash`, `prev_hash` or `recorded_at`.
- **Open:** settled in the spec: batches of 500 through `ingest_events`; the business is upserted from the `Business`; a span older than the log is appended and counted as late.

#### B4. CLI: convert and ingest (built 5 Dec)

- **Spec:** [B4-cli.md](specs/B4-cli.md)
- **Goal:** run B2, if built, through B3 from the command line, and migrate `canopy` to Typer ahead of Phase 2. The simulator loads itself with `harbour-sim` (B14), which calls B3 directly.
- **Depends on:** B3; B2 or B13 for real converters.
- **Touches:** `pipeline/canopy/cli.py`, `pipeline/canopy/spans.py` (`read_spans`, `write_spans`, `SpansFileError`), `pipeline/pyproject.toml` (`typer`), `sim/uv.lock` (refreshed when `typer` is added), `pipeline/tests/`, `README.md`.
- **Interface:** Typer CLI: `canopy convert <source> <run_dir> [-o spans.jsonl] [--ingest]`, `canopy ingest <spans.jsonl>` (the JSONL file carries the `Business` on line 1), plus the migrated `canopy verify`.
- **Done when:** `canopy ingest` loads a spans JSONL file (idempotently) and `canopy verify` passes, `canopy convert` wires the converter contract (`-o` and `--ingest`), and `canopy --help` lists all six commands via Typer. (The Phase 1 simulator-to-app exit is already met by B14 + B3 via `harbour-sim`.)
- **Open:** settled in the spec: `--ingest` runs `convert` and `ingest` in one step.

### Checkpoint (settled 5 Dec)

Three Andon incidents, each with a rule-based flag, as set out in [B14](specs/B14-simulator.md#andon-incidents-addressed):
- a payment no input asked for: `unsourced_action` (B7);
- Luna's forgotten attendance policy: `unfollowed_commitment` (B8);
- Mona's salary posted in a shared channel: `disclosure` (B8).

Recorded in idea.md.

### Phase 2: classify and flag

#### B5. Ontology rules and `canopy classify` (B5a built 5 Dec)

- **Spec:** [B5-ontology-rules.md](specs/B5-ontology-rules.md)
- **Goal:** assign each event its business action, and mark commitments.
- **Depends on:** none for the generic rules and the command (covers the seed and `harbour-sim`); B2 for the CoffeeBench rule set (B5b).
- **Touches:** `pipeline/canopy/ontology.py`, `pipeline/canopy/rules/`, `pipeline/canopy/cli.py`, `pipeline/tests/`, `sim/tests/test_sim.py`, `supabase/seed.sql`, `README.md`. The tenth action, `commit_to_party`, is already added (migration 4, the seed, the contract).
- **Interface:** `classify(span: Span, parties: Mapping[str, str] | None = None, rules: Sequence[Rule] = DEFAULT_RULES) -> tuple[str | None, bool, str]`, `classify_events(...)` (pure; reused by B9), and `classify_business(business_id: str, *, rules_source: str | None = None, client=None, dry_run: bool = False) -> ClassifyResult`, from `canopy classify <business> [--rules <source>] [--dry-run]`.
- **Done when:**
  - there is a unit test for each of the 10 actions and one for "only a note can be a commitment";
  - offline tests reproduce the seed's 9 rows and the simulator's 21 classified actions (Incidents A, B and C);
  - the same span always gets the same result;
  - running the command twice gives the same rows and keeps `created_at` on unchanged rows.
- **Open:** the CoffeeBench rule set (B5b), once B2 produces real spans. See the spec.

#### B6. Derived links (built 5 Dec)

- **Spec:** [B6-derived-links.md](specs/B6-derived-links.md)
- **Goal:** link actions to the events they act on wherever a shared identifier shows it.
- **Depends on:** B3 (and B4 for the Typer CLI).
- **Touches:** `pipeline/canopy/links.py`, `pipeline/canopy/cli.py`, `pipeline/tests/`, `sim/tests/test_sim.py`, `README.md`.
- **Interface:** `derive_links_for_events(events: Iterable[dict]) -> list[DerivedLink]` (pure; reused by B9) and `derive_links(business_id: str, *, client=None, dry_run: bool = False) -> LinkResult`, from `canopy link <business> [--dry-run] [--judge]`.
- **Done when:**
  - `acts_on` links are written with `basis = 'derived'` from shared identifiers (`order_id`, `invoice_id`, `deal_id`, `ref`, `tool_call_id`);
  - a rebuild gives the same links, preserves ids, reviews and historical pinned heads on surviving links, and leaves judged links untouched;
  - each newly inserted link pins the chain head it saw;
  - offline tests reproduce the seed's two derived links and the simulator's 14 derived links (leaving incident A as the sole unlinked payment).
- **Open:** settled in the spec: shared keys are `order_id`, `invoice_id`, `deal_id`, `ref` and `tool_call_id` (CoffeeBench's B2 will emit its ids into these); rebuilding diffs `basis = 'derived'` by `(from_event, to_event, kind)` so reviews on surviving links stay attached.

#### B7. Flag 1: unsourced action (built 5 Dec)

- **Spec:** [B7-unsourced-action.md](specs/B7-unsourced-action.md)
- **Goal:** flag agent actions that trace back to no input with an outside origin.
- **Depends on:** B5, B6.
- **Touches:** `pipeline/canopy/flags/unsourced.py`, `pipeline/canopy/flags/store.py` (`load_link_status`), `pipeline/tests/`, `supabase/seed.sql` (the seed flag's wording).
- **Interface:** `find(events, parties=(), stored_links=(), *, rules=DEFAULT_RULES) -> list[FlagSpec]` (pure; reused by B9) and `run(business_id, *, client=None, dry_run=False) -> FlagResult`, from `canopy flag <business>`.
- **Done when:**
  - it fires on the seed's catering case and on the simulator's incident A;
  - it does not fire on sourced actions;
  - each flag pins the head it saw;
  - it rebuilds without orphaning reviews, or the spec says when it does.
- **Open:** settled in the spec. Actions that need a source are those classified `pay`, `spend` or `commit_to_party`. The trace goes to any depth along `acts_on`, `follows` and `triggers` links. Actions and derived links are recomputed in memory, and a link sources an action only if it is confirmed (derived and not dismissed, or judged and confirmed).

#### B8. Flags 2 and 3: unfollowed commitment and disclosure (built 5 Dec)

- **Goal:** the second and third flags, in the same shape as B7.
- **Depends on:** B5, B14 (the clock-in inputs, channel audiences and confidential files it reads).
- **Touches:** two new modules under `pipeline/canopy/flags/`.
- **Interface:** `find()` (pure) and `run(business_id, *, client=None, dry_run=False) -> FlagResult` in each, run by `canopy flag`; shared `canopy/flags/store.py` for loading and rebuilding flags in place. Spec: [B8-flags.md](specs/B8-flags.md).
- **Done when:** the same checks as B7 pass; `unfollowed_commitment` fires on the seed and on the simulator's incident B; `disclosure` fires on the simulator's incident C.
- **Status:** both rules match the simulator's answer key in offline tests. `unfollowed_commitment` fires on incident B with B5's own classifier (`classify_events`), so `canopy classify` then `canopy flag` produces it on the simulator business. The Supabase-backed tests (`test_flags_db.py`) have not yet run against a live stack.

#### B9. Drift check in `canopy verify` (built 5 Dec)

- **Goal:** recompute derived data rather than trust it.
- **Depends on:** B5–B8.
- **Touches:** `pipeline/canopy/verify.py`, `pipeline/canopy/cli.py`, `pipeline/tests/`.
- **Interface:** `canopy verify [--business ID] [--head HASH ...] [--no-drift]` re-runs classification, derived links and flags in memory and reports stored rows that differ (`drift_classification`, `drift_link`, `drift_flag`, `drift_error`), as problems in its existing report; spec: [B9-drift-check.md](specs/B9-drift-check.md).
- **Done when:** a test that changes one stored classification, link and flag gets each reported; an unchanged store reports nothing.
- **Decided:**
  - judged links are not compared: a model's answer is not a recomputation, and the chain and `head_hash` cover their integrity;
  - identity, not wording: rationales and flag summaries are not compared;
  - flags are recomputed from the recomputed commitments, so drift is reported once, at the layer where it happened;
  - rules with no `find()` are skipped and named, and hand-written flags of rules outside `RULES` are not compared;
  - rules see the links' review status (`v_links`), as `canopy flag` does, so a confirmed judged link or a dismissed derived one is not reported as drift;
  - on by default; `--no-drift` turns it off. The seed's `harbour` reports no drift.

### Phase 3: graph and auditor

#### B10. Judged links via an LLM (built 5 Dec)

- **Spec:** [B10-judged-links.md](specs/B10-judged-links.md)
- **Goal:** propose links that no shared identifier shows ("a customer asked"), labelled as judged. The demo's flags do not depend on it.
- **Depends on:** B6.
- **Touches:** `pipeline/canopy/links.py`, `pipeline/canopy/cli.py`, `pipeline/pyproject.toml` (`anthropic`), `pipeline/tests/`, `scripts/demo.sh`.
- **Interface:** `judge_links(business_id, *, client=None, model_client=None, dry_run=False, max_calls=4, cache_dir=None) -> JudgeResult`, from `canopy link <business> --judge [--max-calls N]` (derived links first, then judged).
- **Done when:**
  - each link stores `basis = 'judged'`, a rationale and its evidence events, and shows as suggested until reviewed;
  - a test with a mocked model checks what is stored;
  - the cost of a run is bounded and its answers are cached, so a re-run makes no calls.
- **Decided:** model `claude-opus-5-5` (override with `CANOPY_JUDGE_MODEL`), effort medium, structured output, server-side fallback on refusal. Candidates are whole windows of 120 events (overlap 20, reasoning skipped), not pre-picked pairs, since "a customer asked" links are the ones no rule finds; validation, not the prompt, guarantees a link's shape. Answers are cached on disk by prompt hash; `--max-calls` (default 4) bounds a run. Reviewed judged links are never deleted. The simulated week (115 non-reasoning events) is one window, one call.

#### B11. Tamper demo (built 5 Dec)

- **Goal:** show what catches each kind of tampering.
- **Depends on:** B0.
- **Touches:** `pipeline/canopy/tamper.py`, `pipeline/canopy/cli.py`.
- **Interface:** `canopy tamper BUSINESS [--seq N] [--db-url URL] [--yes]`; spec: [B11-tamper.md](specs/B11-tamper.md).
- **Done when:**
  - the edit is caught by `verify_chain()`;
  - the re-chained log passes `verify_chain()` and is caught only by `heads_ok` and `canopy verify --head`;
  - it runs only against the local stack or a disposable copy, never the shared project.
- **Decided:** a Python subcommand, `canopy tamper`, over direct Postgres (psycopg), refusing any non-local host; dry run unless `--yes`.

#### B12. End-to-end demo script (built 5 Dec; run on the local stack 5 Dec)

- **Spec:** [B12-demo-script.md](specs/B12-demo-script.md)
- **Goal:** one command that builds the demo from nothing.
- **Depends on:** B4, B5–B8, B11; B10 if judged links are shown.
- **Touches:** `scripts/demo.sh`, `pipeline/tests/test_demo_script.py`, `README.md`.
- **Interface:** `scripts/demo.sh [--no-reset] [--judge] [--tamper]`: reset, `harbour-sim`, classify, link, flag, verify, in that order; `--judge` adds `canopy link harbour-sim --judge` after the derived links; `--tamper` ends with `canopy tamper harbour-sim --yes`.
- **Done when:** it runs clean from an empty local stack and the app shows the result.
- **Decided:** judged links on the simulated week are opt-in (`--judge`), because they cost an API call; the seed's `harbour` keeps its hand-written ones. Tamper is opt-in and last; the script skips it with a note on a branch without B11.
- **Status:** on 5 Dec, from a reset local stack, the default run exits 0: 122 events, 21 classifications, 14 derived links, the three flags (one per incident), and `canopy verify` ok with no drift. `v_flags` and `v_chain_status` read with the anon key show the same. A `--no-reset` re-run changes nothing. `--tamper` is caught at each stage as B11 says. `--judge` has not been run live yet.

### Stretch

- **B1, B2. CoffeeBench**, to show Canopy on real agent behaviour (see Phase 1).
- **B13. Agent Town converter**, for the input-provenance case: `converters/agent_town.py`, `convert(run_dir) -> tuple[Business, Iterator[Span]]`, with golden fixtures like B2.
- A fourth simulator incident (Mona's invented delivery plan, the confidentiality breach, or messages on a day off), added to B14.

## Frontend track

Built in `app/` with Claude Code, against the seed first and real data later, not from these specs. Screens follow `design-system/DESIGN_SYSTEM.md` section 12. The views each screen reads are in [data-contract.md](data-contract.md).

- **F1.** App skeleton, mock data from the seed, owner home (12.1) with the café map and flag cards. Done 5 Dec on `zayan/frontend`. Connecting to Supabase waits on the hosted project.
- **F2b.** Week view on `v_trace`, `v_flags` and `v_links`: events by day and agent, and each flag drawn across the days it built up over. First version done 5 Dec.
- **F2.** Trace view on `v_trace`, one agent at a time. Waits on: B0; real data from B14 and B3 (`harbour-sim`).
- **F3.** Flag detail on `v_flags`, `v_links` and `v_trace`, with derived and judged links clearly marked, and review through `review()`. First version done 5 Dec against the seed; the `disclosure` pattern waits on real flags from B8.
- **F4.** Graph view on `v_graph_nodes` and `v_graph_edges`. Waits on: B0.
- **F5.** Auditor view on `v_chain_status` and `v_trace`: chain status, heads, read-only record. First version (the Log screen) done 5 Dec; the tamper story waits on B11.

UX sketches four screens in Phase 0: owner's first screen, flag detail, trace and graph.

## Working rules

- Each backend work item is built from its spec (see "How to write a spec from a work item"). A change of scope goes back into the spec first.
- Change the contract only through a new migration plus an edit to [data-contract.md](data-contract.md), in one commit. Update `app/src/data/types.ts` in the same commit.
- Never edit an applied migration; add a new one. Until the hosted Supabase project exists, nothing shared has applied them, so they were edited in place once (5 Dec); from then on this rule holds.
- Run `supabase test db` after any schema change.
- Run `supabase db reset` after pulling schema changes. It re-applies the migrations and the seed.
- Converters and the simulator produce `canopy.spans.Span` objects plus the business's agents and parties, and nothing else. Ingest takes only these, and is the only code that writes events.
- Every judged link carries a rationale and its evidence events. The database refuses one without them.
- Run `uv run canopy verify` against the local stack after changing how events are written. If `canopy_event_hash()` changes, change `canopy.verify.event_hash` in the same commit and re-dump `pipeline/tests/fixtures/seed_events.json`.
- Before using any dataset, read its entry in "Data-use cautions" in [track-2-demo-data.md](track-2-demo-data.md).

## Open questions

- ~~The second flag rule. The target incidents.~~ Settled 5 Dec: three flags and three Andon incidents, in [B14](specs/B14-simulator.md).
- The owner's first screen.
- ~~Who builds in Lovable.~~ Settled 5 Dec: no Lovable; the frontend is `app/` in this repo.
- Hosted Supabase project: who creates it, and in which account.
- ~~Flag triage.~~ Settled 5 Dec: `review()` adds an append-only review; `v_flags.status` shows the latest. `flags.status` is no longer written. Reviewers are self-declared until there is sign-in. Reviews name flags and links by id; if those are deleted and rebuilt, their reviews are orphaned. [B6](specs/B6-derived-links.md) settles this for derived links by diffing in place by `(from_event, to_event, kind)`; [B8](specs/B8-flags.md) settles it for flags the same way: a flag is matched by `(business, rule, event_ids)`; an unchanged one keeps its id, reviews and pinned head, and a changed summary is updated in place. B7 uses the same store.
- `agents` and `parties` can still be edited and are outside the chain. Changing a party's kind changes what counts as an outside origin.
- Anchoring. A database superuser could rewrite the whole chain consistently. Partly addressed 5 Dec: flags, links and reviews pin the head they saw (`v_chain_status.heads_ok`), and `canopy verify --head HASH` checks a head noted outside the database. A superuser can still rewrite the pinned heads too, so only a head kept outside the database is a real anchor. Publishing one per day is the vision.
