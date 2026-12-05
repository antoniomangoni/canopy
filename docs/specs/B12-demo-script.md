# B12. End-to-end demo script

**Item:** [roadmap.md#b12](../roadmap.md)  **Status:** agreed

## Goal

`scripts/demo.sh` builds the demo from nothing on the local stack: it resets the database, loads the simulated week, classifies it, links it, flags it and verifies it, and stops at the first step that fails. Afterwards the app, pointed at the local stack with `VITE_BUSINESS_ID=harbour-sim`, shows the week and its flags. With `--tamper` it ends with the tamper demo.

## Context

- Roadmap item B12. Uses: `supabase db reset` (migrations and the seed), `harbour-sim` ([B14](B14-simulator.md), loads through [B3](B3-ingest.md)), `canopy classify` ([B5](B5-ontology-rules.md)), `canopy link` ([B6](B6-derived-links.md)), `canopy flag` ([B8](B8-flags.md); B7's rule is skipped until it exists), `canopy verify`, and `canopy tamper` ([B11](B11-tamper.md)).
- The app reads the views with the anon key ([data-contract.md](../data-contract.md)); `app/README.md` says how to point it at Supabase.

## Interface

```
scripts/demo.sh [--no-reset] [--judge] [--tamper] [--help]
```

- `--no-reset`: skip `supabase db reset`. Every later step is safe to re-run (ingest skips spans it has, the others rebuild in place), so this re-runs the pipeline on the current database.
- `--judge`: after the derived links, run `canopy link harbour-sim --judge` ([B10](B10-judged-links.md)). Off by default: it needs Anthropic credentials and costs money on the first run (re-runs come from its cache).
- `--tamper`: after verify, run `canopy tamper harbour-sim --yes`. Off by default, because it leaves the log rewritten, and the app then shows a broken record.
- Environment: the env file is `$CANOPY_ENV_FILE`, else `<repo>/.env` (from `.env.example`). It must set `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`.
- Exit codes: 0 when every step ran; otherwise the failing step's exit code, after a line naming the step. 2 for usage errors and failed preflight checks.

## Behaviour

1. **Preflight**, before anything changes:
   - `supabase` and `uv` are on `PATH`;
   - the env file exists and sets `SUPABASE_URL` and a non-empty `SUPABASE_SERVICE_KEY`;
   - `SUPABASE_URL`'s host is `127.0.0.1` or `localhost`. The script resets and rewrites the database, so it refuses any other host, with no override.
2. **Reset:** `supabase db reset` from the repo root. Migrations and the seed (`harbour`) are re-applied.
3. **Load:** in `sim/`, `uv run --env-file <env> harbour-sim`.
4. **Classify, link, flag, verify:** in `pipeline/`, `uv run --env-file <env> canopy <command> harbour-sim` for `classify`, `link` and `flag`, then `canopy verify --business harbour-sim`.
5. **Tamper** (only with `--tamper`): if `canopy tamper --help` succeeds, run `canopy tamper harbour-sim --yes`; if the command does not exist yet (B11 not merged), print that it was skipped and carry on.
6. **Done:** print what to look at next: the flags expected on the simulated week (disclosure: incident C; unfollowed commitment: incident B; unsourced action: incident A, once B7 is merged), and how to point the app at the local stack (`VITE_SUPABASE_URL=http://127.0.0.1:54321`, the anon key from `supabase status`, `VITE_BUSINESS_ID=harbour-sim`).

Each step prints a header (`==> Load the simulated week`) before it runs, so a screen recording reads as a story. `set -euo pipefail`; a failing step prints `demo.sh: <step> failed (exit N)` and the script exits with that code.

## Decisions

- **Judged links (cost):** opt-in. By default the demo shows only derived links on the simulated week; `--judge` adds `canopy link harbour-sim --judge` (B10), whose answers are cached. The seed's business (`harbour`) keeps its hand-written judged links for the app's "judged" state.
- **Shell, not a `canopy` command:** the steps span the Supabase CLI and two uv projects (`sim/`, `pipeline/`); `canopy` does not depend on the simulator, by design (B14).
- **Which business:** `harbour-sim`, the simulated week, because the demo's three incidents are there. The seed's `harbour` is reset but not re-run, so its hand-written classifications, links, flags and review stay as the seed wrote them.
- **Tamper opt-in and last:** it rewrites the record, so it runs after everything else and only when asked.

## Test plan

- `pipeline/tests/test_demo_script.py` runs `scripts/demo.sh` with a temporary `PATH` holding stub `supabase` and `uv` executables that log their working directory and arguments, and a temporary env file (`CANOPY_ENV_FILE`). Cases:
  - the default run calls, in order: `supabase db reset`; `harbour-sim` in `sim/`; `canopy classify`, `link`, `flag` with `harbour-sim` and `verify --business harbour-sim` in `pipeline/`; each `uv run` gets `--env-file`; exit 0; no tamper call;
  - `--no-reset` skips the reset;
  - `--tamper` adds `canopy tamper harbour-sim --yes` last; when the stub says `tamper --help` fails, it is skipped with a message and the exit is still 0;
  - a failing step (the stub `uv` exits 3 for `canopy link`) stops the script there, names the step, exits 3, and nothing after it runs;
  - preflight: a missing env file, a missing service key, and a non-local `SUPABASE_URL` each exit 2 with nothing run; an unknown option exits 2.
- Manual, on a machine with Docker: `supabase start`, `scripts/demo.sh`, then the app on `harbour-sim` shows the flags.

## Out of scope

- Starting the stack (`supabase start`): it is slow and needs Docker; the script assumes it is up and `supabase db reset` fails clearly if not.
- Starting the app or writing `app/.env.local`; the script prints what to set.
- Recording the video.
