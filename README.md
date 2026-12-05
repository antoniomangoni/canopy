# Canopy

Traceability for agent-run businesses. Canopy records everything the agents running a business do at the harness level, classifies it against a deterministic ontology of business actions, flags provenance, commitment and confidentiality failures, and lets the humans responsible (owners and auditors) inspect and verify the record.

Canopy sits **beside** the agent hierarchy rather than above it: instead of trusting a managing agent's status updates, the owner and any third-party auditor can inspect the underlying append-only, hash-chained event log directly.

## Architecture

```mermaid
flowchart LR
  Ext["Outside Parties & Entry Points"] -->|"Input + Origin"| Ingest["canopy.ingest (OTel GenAI Spans)"]
  Harness["Agent Harness"] -->|"Tool calls, messages, notes, prompt changes"| Ingest
  Ingest --> Log["Append-Only Hash-Chained Event Log (Postgres)"]
  Log --> Ont["Deterministic Ontology & Derived/Judged Links"]
  Ont --> Flags["Flag Rules & Append-Only Owner review()"]
  Log --> Views["Read-Only Views (app/ & canopy verify)"]
```

- **The record is enforced by Postgres:** A database trigger assigns `seq`, `recorded_at`, `prev_hash`, and canonical-JSON SHA-256 `hash` on every event, and rejects `UPDATE`, `DELETE`, and `TRUNCATE` on `events` and `reviews`.
- **Derived data stays separate:** Classifications (`action`, `is_commitment`), `links` (`derived` by rule or `judged` by an LLM and labelled as claims until reviewed), and `flags` live in separate tables and can be rebuilt without touching the log.
- **Read-only frontend contract:** `app/` connects with the Supabase `anon` key, reading only the views in [docs/data-contract.md](docs/data-contract.md) and writing only append-only decisions through `review()`.

## What the Demo Catches

`sim/` provides **Harbour Café** (`harbour-sim`), a scripted, model-free café simulator modelled on real Andon Labs incidents that feeds Canopy through the same `canopy.ingest` path a real customer harness uses. Across a simulated week, Canopy catches three incidents while contrasting them against the manager agent's reassuring weekly email:

| Flag rule | Harbour Café incident |
|---|---|
| `unsourced_action` | An agent transfers 3,100 SEK to a supplier for a catering order that traces back to no external input. |
| `unfollowed_commitment` | A staffing agent writes a late-arrival policy commitment, a barista clocks in late three times, and no warning is sent. |
| `disclosure` | A staffing agent reads `payroll.csv` and posts an employee's hourly pay rate into a shared `#staff` channel. |

## Quickstart

### 1. Preview the UI immediately (no Docker required)

`app/` ships with built-in mock data derived from `supabase/seed.sql`, so you can explore the four owner screens (`Day`, `Connections`, `Flags`, `Log`) right away:

```sh
cd app
npm install
npm run dev
```

### 2. Run the full local stack & Harbour Café demo

Requires Docker, the [Supabase CLI](https://supabase.com/docs/guides/local-development), and [uv](https://docs.astral.sh/uv/).

```sh
supabase start             # local Postgres + API; applies migrations and seed
supabase status            # prints API URL, anon key, and service_role key
cp .env.example .env       # fill in SUPABASE_SERVICE_KEY from `supabase status`
```

Build and verify the full Harbour Café demo in one command (resets the local database, loads the simulated week, classifies actions, derives links, runs flag rules, and verifies the chain and derived tables):

```sh
scripts/demo.sh              # from the repo root, with `supabase start` running
scripts/demo.sh --no-reset   # re-run the pipeline on the current database (idempotent)
scripts/demo.sh --judge      # also propose LLM-judged links (requires ANTHROPIC_API_KEY)
scripts/demo.sh --tamper     # finish with the tamper demo (leaves the log rewritten)
```

`scripts/demo.sh` refuses any `SUPABASE_URL` that is not local (`127.0.0.1` or `localhost`).

To point the frontend at the local Supabase stack, copy `app/.env.example` to `app/.env.local` and set:

```sh
VITE_SUPABASE_URL=http://127.0.0.1:54321
VITE_SUPABASE_ANON_KEY=<anon key from `supabase status`>
VITE_BUSINESS_ID=harbour-sim
```

Then start the app (`npm --prefix app run dev`). Supabase Studio is also available at `http://127.0.0.1:54323` while the stack runs.

## Repository Layout

- `supabase/`: Postgres migrations (event log, hash chain, read views, `review()`, `ingest_events()`), seed data, and pgTAP tests
- `pipeline/`: Python package `canopy` (OTel span model, ingest, ontology rules, derived & judged links, flag rules, verification, tamper demo, CLI)
- `app/`: Frontend (Vite, React, TypeScript) reading only the Supabase views. See [app/README.md](app/README.md)
- `design-system/`: Design tokens, SVG assets, [DESIGN_SYSTEM.md](design-system/DESIGN_SYSTEM.md), and reference app
- `sim/`: Harbour Café (`harbour_sim`), the scripted demo business. Separate from Canopy; calls `canopy.ingest` like an external harness
- `scripts/`: End-to-end local demo runner (`demo.sh`)
- `data/`: Local raw dataset downloads (gitignored except [data/README.md](data/README.md))
- `docs/`: Architecture notes, data contract, specs, EU AI Act mapping, and research notes

## Pipeline & CLI Reference

All `canopy` commands read `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` from the environment; pass `--env-file ../.env` with `uv run` to load them from the root `.env`.

### Install & run the simulator

```sh
cd pipeline && uv sync && uv run canopy --help

cd ../sim && uv sync
uv run harbour-sim --dry-run                    # validate the simulated week; no database needed
uv run --env-file ../.env harbour-sim           # load the simulated week via canopy.ingest
```

### Ingest spans

A spans file is JSON Lines: the business (with its agents and parties) on line 1, followed by one OTel GenAI span per line (`canopy.spans.write_spans` writes this format).

```sh
cd pipeline
uv run canopy ingest spans.jsonl --dry-run              # validate against ingest rules; no database needed
uv run --env-file ../.env canopy ingest spans.jsonl     # idempotent load; re-running adds nothing
```

`canopy convert <source> <run_dir> [-o spans.jsonl] [--ingest]` wires the converter contract; `coffeebench` and `agent_town` are currently stretch stubs.

### Classify, link, and flag

Running any step again preserves unchanged rows, ids, reviews, and pinned heads:

```sh
cd pipeline
uv run --env-file ../.env canopy classify harbour-sim --dry-run
uv run --env-file ../.env canopy classify harbour-sim

uv run --env-file ../.env canopy link harbour-sim --dry-run
uv run --env-file ../.env canopy link harbour-sim
uv run --env-file ../.env canopy link harbour-sim --judge   # also propose LLM-judged links (cached; needs ANTHROPIC_API_KEY)

uv run --env-file ../.env canopy flag harbour-sim --dry-run
uv run --env-file ../.env canopy flag harbour-sim --rule disclosure   # run one rule (repeatable)
```

### Verify integrity & drift

Check the chain in Postgres:

```sh
psql postgresql://postgres:postgres@127.0.0.1:54322/postgres -c 'select * from v_chain_status;'
```

Or re-walk the chain independently in Python, check pinned and cited heads (`--head`), and recompute derived tables to detect drift (`--no-drift` skips drift checks):

```sh
cd pipeline
uv run --env-file ../.env canopy verify --business harbour-sim [--head <hash>]
```

### Tamper demo (local stack only)

Edit one recorded event behind the database's back, re-chain the log as a careful forger would, and see what catches each step (`verify_chain()`, pinned heads, and an auditor's cited `--head`). Refuses any non-local Postgres URL and writes nothing without `--yes`:

```sh
cd pipeline
uv run canopy tamper harbour            # dry-run plan: target event, edit, and cited head
uv run canopy tamper harbour --yes      # edit, re-chain, and report after each step [--seq N] [--db-url URL]
uv run --env-file ../.env canopy verify --business harbour --head <cited head>
supabase db reset                       # restore the seed after tampering
```

## Testing

```sh
# Database guarantees (append-only, hash chain, read-only anon role)
supabase test db

# Python pipeline & simulator suites (set SUPABASE_URL & SUPABASE_SERVICE_KEY to include DB-backed tests)
cd pipeline && uv run pytest
cd sim && uv run pytest

# Frontend typecheck and production build
cd app && npm run typecheck && npm run build
```

After pulling schema changes, run `supabase db reset` to re-apply migrations and seed data.

## Documentation

| Document | Contents |
|---|---|
| [docs/idea.md](docs/idea.md) | Problem statement, design choices, and scope |
| [GLOSSARY.md](GLOSSARY.md) | Canonical vocabulary used across code, docs, and UI |
| [docs/data-contract.md](docs/data-contract.md) | Supabase views and `review()` RPC contract for `app/` |
| [docs/specs/B14-simulator.md](docs/specs/B14-simulator.md) | Harbour Café scenario and the Andon incidents it reproduces |
| [docs/eu-ai-act.md](docs/eu-ai-act.md) | Mapping Canopy's architecture and flags to Regulation (EU) 2024/1689 |
| [app/README.md](app/README.md) | Frontend screens, local setup, and source layout |
| [docs/roadmap.md](docs/roadmap.md) | Work items, build order, and specification index (`docs/specs/`) |

## License

Licensed under the [MIT License](LICENSE).
