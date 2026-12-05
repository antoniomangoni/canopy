# B11. Tamper demo

**Item:** [roadmap.md#b11](../roadmap.md)  **Status:** agreed

## Goal

`canopy tamper <business> --yes` edits one recorded event behind the database's back, then re-chains the log the way a careful forger would, and after each step reports which check catches it. The demo shows that the database catches a plain edit, and that a log rewritten end to end still loses every head that was noted down before the rewrite.

## Context

- Roadmap item B11. Depends on B0 only: the chain trigger, the append-only guard `events_no_update_delete`, `verify_chain()`, `missing_heads()` and `v_chain_status.heads_ok` in [20261205000001_event_log.sql](../../supabase/migrations/20261205000001_event_log.sql) and [20261205000003_canonical_hash_reviews_heads.sql](../../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql).
- The same two steps already run inside the pgTAP suite ([supabase/tests/canopy_test.sql](../../supabase/tests/canopy_test.sql), "Tampering outside the normal path"). B11 turns them into a command a person can run and watch.
- Python's independent check: `check_chain` and `check_heads` in [pipeline/canopy/verify.py](../../pipeline/canopy/verify.py), the same code `canopy verify --head` runs.
- Consumers: B12 (the end-to-end demo script) runs it last; F5 (the auditor view) shows `heads_ok` and the chain state it changes.

## Interface

### CLI

```
canopy tamper BUSINESS [--seq N] [--db-url URL] [--yes]
```

- `--seq N`: the event to edit. Default: the business's latest `money` event, else its last event.
- `--db-url URL`: a direct Postgres URL. Default: `$SUPABASE_DB_URL`, else the local stack's `postgresql://postgres:postgres@127.0.0.1:54322/postgres`.
- `--yes`: actually write. Without it the command prints the plan (business, event, the edit it would make, the head it would cite) and writes nothing.
- Exit codes: 0 when every check caught what it should; 1 when one did not (the demo found a real gap) or the business or event does not exist; 2 for usage errors and for a refused, non-local database.

### Python API (`pipeline/canopy/tamper.py`)

```python
LOCAL_DB_URL = "postgresql://postgres:postgres@127.0.0.1:54322/postgres"

def is_local(db_url: str) -> bool            # host is localhost, 127.0.0.1 or ::1
def plan_edit(payload: dict) -> dict         # pure: the tampered payload

@dataclass(frozen=True)
class ChainCheck:
    step: str                     # "before", "edited", "re-chained"
    head: str | None              # the business's head after this step
    chain_ok: bool                # verify_chain()
    first_bad_seq: int | None
    heads_ok: bool                # v_chain_status.heads_ok
    missing_heads: dict[str, int] # missing_heads() counted by source: flags, links, reviews
    python_problems: list[dict]   # check_chain + check_heads with the cited head, as canopy verify reports them

@dataclass(frozen=True)
class TamperReport:
    business_id: str
    seq: int
    event_id: str
    before_payload: dict
    after_payload: dict
    cited_head: str               # the head before any change, as an auditor would have noted it
    checks: list[ChainCheck]      # before, edited, re-chained
    failures: list[str]           # expectations not met; empty when the demo went as it should

@dataclass(frozen=True)
class TamperPlan:                 # what --yes would do; reading only
    business_id: str
    seq: int
    event_id: str
    before_payload: dict
    after_payload: dict
    cited_head: str

def expectations(checks: list[ChainCheck], seq: int) -> list[str]   # pure
def plan_demo(business_id: str, *, seq: int | None = None, db_url: str | None = None,
              conn=None) -> TamperPlan                                # reads only
def pick_seq(conn, business_id: str) -> int
def check(conn, business_id: str, cited_head: str | None, step: str) -> ChainCheck
def run_demo(business_id: str, *, seq: int | None = None, db_url: str | None = None,
             conn=None) -> TamperReport
```

Errors: `ValueError` for a non-local URL (raised before connecting; the CLI exits 2), `LookupError` for an unknown business, an unknown seq or a business with no events (exit 1). `run_demo` stops after "before" with that check's failure if the log is not clean, writing nothing.

Reads and writes `events` directly over Postgres (psycopg), as the `postgres` role. Reads `verify_chain()`, `v_chain_status`, `missing_heads()`. Writes nothing else.

## Behaviour

1. **Refuse anything but a local database.** If the URL's host is not `localhost`, `127.0.0.1` or `::1`, stop with exit 2 before connecting: "canopy tamper only runs against a local stack". There is no override.
2. **Before.** Note the head (`canopy_head(business)`): this is the cited head, the one an auditor would have written down. Check: `verify_chain()` ok, `heads_ok` true, Python finds no problem with the cited head.
3. **Edit.** In one transaction: disable `events_no_update_delete`, set the chosen event's payload to `plan_edit(payload)`, re-enable the trigger, commit. `hash` and `prev_hash` are left as they were. `plan_edit`: if the payload has a numeric `amount_eur` or `amount`, divide it by 10 (rounded to cents), and replace that number in `summary` where it appears (€310 becomes €31); otherwise append " (edited)" to `summary`. Expected: `verify_chain()` is not ok and `first_bad_seq` is the edited seq; `heads_ok` is still true (no hash changed); Python reports a chain problem at that seq.
4. **Re-chain.** In one transaction: disable the guard, recompute `prev_hash` and `hash` with `canopy_event_hash()` for every event from the edited seq to the end, in seq order, re-enable, commit. Expected: `verify_chain()` ok; Python's chain walk ok; Python reports the cited head missing (`cited_head`). `heads_ok` is false if any flag, link or review pinned a head at or after the edited seq; if none did, `heads_ok` stays true and the report says that only the cited head caught it.
5. **Report** after each step: one block per step with the head (first 12 characters), `verify_chain`, `heads_ok` with the missing heads by source, and Python's problems by rule. The command ends with "as expected" or the list of failures, and the reminder: "The log is now rewritten. Restore it with `supabase db reset`."

Edge cases:
- Unknown business, or `--seq` not in it: exit 1, nothing written.
- A business with no events: exit 1, "nothing to tamper with".
- Running it on a log that is already broken or rewritten: "before" must be clean, so it reports what it found, stops there with exit 1, and writes nothing.
- Every write is in a transaction; if a step fails midway it rolls back and the trigger is never left disabled.

## Decisions

- **SQL snippet or Python subcommand:** a Python subcommand, `canopy tamper`. It has to report Python's own check (`canopy verify --head`) after each step, B12 wants one command, and it can refuse a non-local database before it connects. The SQL already in the pgTAP suite stays as the database's own test of the same story.
- **Only a local stack, enforced:** by the URL's host, with no override flag, because the shared project's events must never be rewritten. A disposable copy means a local stack.
- **Direct Postgres, not REST:** disabling a trigger needs the table owner; the REST API (even with the service key) cannot. The new dependency is `psycopg[binary]`.
- **Which event:** the latest payment, because "€310 became €31" reads at a glance in a video; `--seq` picks any other.
- **Dry run by default:** the command rewrites the record, so writing needs `--yes`.
- **No undo:** the record is append-only by design, so there is no clean way back. `supabase db reset` restores the seed; a simulator business is re-run with `harbour-sim`.

## Test plan

- `tests/test_tamper.py` (pure): `is_local` for localhost, 127.0.0.1, ::1, a Supabase cloud host, and a URL with no host; `plan_edit` on an `amount_eur` payment (310 → 31 and "€310" → "€31" in the summary), on `amount`, and on a payload without an amount; `expectations` returns nothing for the expected three checks, and names the failure when the edit is not caught, when `first_bad_seq` is wrong, when the re-chained log still fails `verify_chain`, and when the cited head is not reported missing.
- `tests/test_tamper.py` (`run_demo` with a fake connection): the right SQL in the right order, the guard re-enabled even when the update raises, and no connection attempted for a non-local URL.
- `tests/test_tamper_db.py`: against the local stack (skips unless `SUPABASE_DB_URL` is set and local). On a freshly reset seed, `run_demo("harbour")` edits seq 14, the edited check reports `first_bad_seq` 14, the re-chained check has `heads_ok` false with 2 missing flag heads (as the pgTAP test asserts), and `failures` is empty.
- `tests/test_cli.py`: `canopy tamper` without `--yes` writes nothing and prints the plan; exit codes 0, 1 and 2; a cloud URL is refused with exit 2.
- Manual: `supabase db reset`, `canopy tamper harbour --yes`, then `canopy verify --head <the cited head>` reports it missing.

## Out of scope

- Detecting edits to `agents` and `parties`, which sit outside the chain (roadmap, Open questions).
- Showing the tamper story in the app: F5 reads `v_chain_status` and shows whatever state the log is in.
- Anchoring heads outside the database (a timestamping service or a public post). Today the cited head is whatever the auditor noted.
