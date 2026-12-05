# Canopy

Traceability for agent-run businesses. Canopy records everything the agents running a business do, classifies it against an ontology of business actions, and lets the humans responsible see it and check it.

- What is built and why: [docs/idea.md](docs/idea.md)
- Terms: [GLOSSARY.md](GLOSSARY.md)
- How and in what order: [docs/roadmap.md](docs/roadmap.md)
- What the frontend reads: [docs/data-contract.md](docs/data-contract.md)
- The demo business and the Andon incidents it reproduces: [docs/specs/B14-simulator.md](docs/specs/B14-simulator.md)
- How Canopy connects to the EU AI Act: [docs/eu-ai-act.md](docs/eu-ai-act.md)

This repo holds the database schema, the Python pipeline and the frontend (`app/`), which reads only the Supabase views described in the data contract.

## Layout

- `supabase/`: migrations (event log, hash chain, read views) and seed data
- `pipeline/`: Python package `canopy` (converters, ingest, classification, links, flags)
- `app/`: the frontend (Vite, React, TypeScript). See [app/README.md](app/README.md)
- `design-system/`: the designer's tokens, SVG assets and DESIGN_SYSTEM.md
- `sim/`: Harbour Café, the scripted demo business (package `harbour_sim`). Not part of Canopy: it uses the `canopy` package the way a real customer's harness would
- `data/`: raw dataset downloads, gitignored
- `docs/`: design and research notes

## Setup

Needs Docker, the [Supabase CLI](https://supabase.com/docs/guides/local-development) and [uv](https://docs.astral.sh/uv/).

```sh
supabase start             # local Postgres + API; applies migrations and seed
supabase status            # URLs and keys
cp .env.example .env       # fill in SUPABASE_SERVICE_KEY from `supabase status`

cd pipeline
uv sync
uv run pytest
uv run canopy --help
```

Play the simulated week (no database needed with `--dry-run`):

```sh
cd sim
uv sync
uv run pytest
uv run harbour-sim --dry-run   # without --dry-run it loads the week through canopy.ingest (needs the env vars above)
```

Load spans into the event log. A spans file is JSON Lines: the business (with its agents and parties) on the first line, one span per line after it. `canopy.spans.write_spans` writes one. The commands read `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` from the environment; `--env-file` passes them from `.env`:

```sh
cd pipeline
uv run canopy ingest spans.jsonl --dry-run              # check against ingest's rules; no database needed
uv run --env-file ../.env canopy ingest spans.jsonl     # load it; running it again adds nothing
uv run --env-file ../.env canopy convert coffeebench <run_dir> -o spans.jsonl --ingest   # a converter, to a file and/or the log
```

Classify events into ontology actions and commitments, and derive `acts_on` links from shared identifiers (`order_id`, `invoice_id`, `deal_id`, `ref`, `tool_call_id`). Running either again keeps unchanged rows:

```sh
uv run --env-file ../.env canopy classify harbour-sim --dry-run
uv run --env-file ../.env canopy classify harbour-sim
uv run --env-file ../.env canopy link harbour-sim --dry-run
uv run --env-file ../.env canopy link harbour-sim
```

Run the flag rules. Each rule rebuilds its own flags in place: unchanged flags keep their id, reviews and pinned head. `unsourced_action` classifies and derives links in memory, so it needs no `classify` or `link` run first:

```sh
uv run --env-file ../.env canopy flag harbour-sim --dry-run                 # every rule; reads only
uv run --env-file ../.env canopy flag harbour-sim --rule disclosure        # one rule (repeatable)
```

`canopy` has no `sim` command: the simulator loads itself with `harbour-sim`. `canopy link --judge` waits on Phase 3.

Build the whole demo on the local stack in one go (reset, load the simulated week, classify, link, flag, verify). It refuses any `SUPABASE_URL` that is not local, and stops at the first step that fails:

```sh
scripts/demo.sh              # from the repo root, with `supabase start` already up
scripts/demo.sh --no-reset   # re-run the pipeline on the current database
scripts/demo.sh --tamper     # finish with the tamper demo (leaves the log rewritten)
```

Test the database's guarantees (append-only, hash chain, read-only frontend role):

```sh
supabase test db
```

After pulling schema changes, run `supabase db reset` to re-apply the migrations and the seed.

Check the record is intact:

```sh
psql postgresql://postgres:postgres@127.0.0.1:54322/postgres -c 'select * from v_chain_status;'
```

Or re-walk it in Python, independently of the database's own check. `--head` names a head noted down earlier, which must still be in the chain:

```sh
cd pipeline
export SUPABASE_URL=http://127.0.0.1:54321 SUPABASE_SERVICE_KEY=<SERVICE_ROLE_KEY from supabase status>
uv run canopy verify [--business harbour] [--head <hash>]
```

Tamper demo: edit one recorded event behind the database's back, re-chain the log as a careful forger would, and see what catches each step. It runs only against a local stack (`$SUPABASE_DB_URL` if set and local, else `postgresql://postgres:postgres@127.0.0.1:54322/postgres`) and refuses anything else. Without `--yes` it prints the plan and writes nothing:

```sh
uv run canopy tamper harbour            # the plan: which event, the edit, the head an auditor would cite
uv run canopy tamper harbour --yes      # edit, re-chain, report after each step [--seq N] [--db-url URL]
uv run canopy verify --business harbour --head <the cited head it prints>   # the auditor's check: the head is gone
supabase db reset                       # the log is append-only; this restores the seed
```

With those two variables set, `uv run pytest` also runs the tests that need the database.

Studio, a web UI for browsing the tables, is at http://127.0.0.1:54323 while the stack runs.
