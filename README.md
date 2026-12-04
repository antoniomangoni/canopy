# Canopy

Traceability for agent-run businesses. Canopy records everything the agents running a business do, classifies it against an ontology of business actions, and lets the humans responsible see it and check it.

- What is built and why: [docs/idea.md](docs/idea.md)
- Terms: [GLOSSARY.md](GLOSSARY.md)
- How and in what order: [docs/roadmap.md](docs/roadmap.md)
- What the frontend reads: [docs/data-contract.md](docs/data-contract.md)

This repo holds the database schema and the Python pipeline. The frontend is a separate Lovable project (`canopy-app`) that reads the Supabase views described in the data contract.

## Layout

- `supabase/`: migrations (event log, hash chain, read views) and seed data
- `pipeline/`: Python package `canopy` (converters, ingest, classification, links, flags)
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

Test the database's guarantees (append-only, hash chain, read-only frontend role):

```sh
supabase test db
```

After pulling schema changes, run `supabase db reset` to re-apply the migrations and the seed.

Check the record is intact:

```sh
psql postgresql://postgres:postgres@127.0.0.1:54322/postgres -c 'select * from verify_chain();'
```

Studio, a web UI for browsing the tables, is at http://127.0.0.1:54323 while the stack runs.
