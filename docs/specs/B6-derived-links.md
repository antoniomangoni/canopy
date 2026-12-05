# B6. Derived links

**Item:** [roadmap.md#b6](../roadmap.md)  **Status:** built

## Goal

After `canopy link <business>`, every agent action that shares a structured identifier with an earlier event has a deterministic `acts_on` link (`basis = 'derived'`) in `links`, pinning the chain head it saw. Re-running is idempotent, preserves owner reviews and historical pinned heads, leaves judged links untouched, and exposes a pure derivation pass that B9 reuses for drift checks.

## Context

- Roadmap item B6. Depends on [B3-ingest.md](B3-ingest.md) (`events` populated with `payload` keys) and [B4-cli.md](B4-cli.md) (Typer `app` where `link` is currently a placeholder).
- Schema: `links`, its `basis` check, and `evidence` rules in [20261205000001_event_log.sql](../../supabase/migrations/20261205000001_event_log.sql); `v_links` in [20261205000002_read_views.sql](../../supabase/migrations/20261205000002_read_views.sql); `links_refs` (same-business guard), `links_pin_head` (`before insert` head pinning), append-only `reviews`, `review()`, `missing_heads()`, and `v_links.status` / `last_review` in [20261205000003_canonical_hash_reviews_heads.sql](../../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql). No new migration is required.
- Data contract: [data-contract.md](../data-contract.md) (`v_links`, `review()`). Derived links show as `confirmed` unless an owner dismisses them via `review()`; judged links show as `suggested` until confirmed.
- Reference payloads from existing specs and fixtures:
  - [supabase/seed.sql](../../supabase/seed.sql): two derived `acts_on` links (`seq 5 -> 7` and `seq 5 -> 8`, rationale `'Both carry order_id 1042.'`), skipping `seq 6` (`reasoning` with `order_id = "1042"`), alongside four judged links and one owner review.
  - [B5-ontology-rules.md](B5-ontology-rules.md) and [B3-ingest.md](B3-ingest.md): business reference keys `order_id`, `invoice_id`, `deal_id`, `ref`, plus `tool_call_id` (copied from `gen_ai.tool.call.id`).
  - [B14-simulator.md](B14-simulator.md) (`harbour-sim`): inputs set `ref` (`OWN-1`..`OWN-3`), `order_id` (`1042`, `1043`), and `invoice_id` (`KV-311`); agent actions reference them via `ref` and `invoice_id`.
- Reused: `client_from_env` and `fetch_events` in `pipeline/canopy/verify.py`; the seed event snapshot `pipeline/tests/fixtures/seed_events.json`.
- Downstream consumers: **B7 (`unsourced_action`)** walks derived links backwards to check whether an action traces back to an `input`; **B9 (drift check)** calls the pure derivation pass in memory; **B10 (`judge_links`)** adds judged links under `canopy link <business> --judge`.
- Stubs: `pipeline/canopy/links.py`, `pipeline/canopy/cli.py`.

## Interface

### Python API (`pipeline/canopy/links.py`)

```python
TYPED_REF_KEYS = ("order_id", "invoice_id", "deal_id")
GENERIC_REF_KEY = "ref"
TOOL_CALL_KEY = "tool_call_id"
ALL_ID_KEYS = (*TYPED_REF_KEYS, GENERIC_REF_KEY, TOOL_CALL_KEY)

LINK_KIND = "acts_on"
DEFAULT_BATCH_SIZE = 500
DEFAULT_DELETE_CHUNK_SIZE = 50


@dataclass(frozen=True)
class DerivedLink:
    from_event: str   # UUID string of the earlier source/anchor event
    to_event: str     # UUID string of the later acting event
    kind: str         # "acts_on"
    rationale: str    # deterministic human-readable explanation


@dataclass(frozen=True)
class LinkResult:
    events_read: int  # events inspected for the business
    derived: int      # derived links produced by the rules
    inserted: int     # new derived rows inserted (or would insert on dry run)
    updated: int      # existing derived rows whose rationale or evidence changed
    kept: int         # existing derived rows left untouched
    removed: int      # stale or duplicate derived rows deleted


def derive_links_for_events(events: Iterable[dict]) -> list[DerivedLink]:
    """Derive links purely from one business's event rows.

    Accepts rows shaped like canopy.verify.fetch_events() (`payload_text`) or
    rows carrying a parsed `payload` dict. Pure; does not mutate inputs;
    reused by B9 for drift checks.
    """


def derive_links(business_id: str, *, client=None,
                 dry_run: bool = False) -> LinkResult:
    """Reconcile derived links for a business in the `links` table.

    Raises ValueError if business_id is blank and LookupError if no business
    with that id exists. Leaves `basis = 'judged'` rows untouched.
    """


def judge_links(business_id: str) -> int:
    """Write LLM-judged links for a business (Phase 3, B10)."""
    raise NotImplementedError("Phase 3")
```

### CLI (`pipeline/canopy/cli.py`)

Remove `"link"` from `PLACEHOLDERS` and register `@app.command(help=COMMANDS["link"])`:

| Command | Arguments and options | Purpose |
|---|---|---|
| `link` | `<business> [--dry-run] [--judge]` | Reconcile derived links for `<business>` via `derive_links()` |

Option details:
- `<business>`: required positional `str` argument (the business id, e.g. `harbour` or `harbour-sim`).
- `--dry-run`: boolean flag, default `False`. Reads the business's events and existing derived links from Supabase and prints what would change, without writing anything. Uses `client_from_env(require_service_key=not dry_run)`, so a dry run works with either `SUPABASE_SERVICE_KEY` or `SUPABASE_ANON_KEY`, whereas real writes require `SUPABASE_SERVICE_KEY`.
- `--judge`: boolean flag, default `False`. Reserved for B10. In B6, passing `--judge` calls `judge_links(business)` upfront, catches `NotImplementedError`, prints `canopy link --judge: not implemented yet (Phase 3)` to stderr, and exits `1` without writing anything.

### Tables read and written

- **Reads:** `businesses` (existence check), `events` (via `canopy.verify.fetch_events`, paged), `links` (filtered to `business_id` and `basis = 'derived'`, paged by `id`), and `reviews` (only when duplicate existing derived rows share the same key, to prefer keeping a reviewed row).
- **Writes:** `links` (`basis = 'derived'` only). Insert rows carry only `business_id`, `from_event`, `to_event`, `kind`, `basis`, `rationale`, and `evidence` (`[]`); `id`, `created_at`, and `head_hash` are never sent on insert and are set by Postgres defaults and the `links_pin_head` trigger.
- Never touches `basis = 'judged'` rows, `events`, `classifications`, `flags`, or `reviews`.

## Behaviour

### 1. Input validation and chronological order (`derive_links_for_events`)

1. Materialise `events` once (supporting one-shot generators) without mutating any caller dict.
2. Validate each event row before linking:
   - `id`: required non-blank string (`strip()` non-empty); duplicate `id`s raise `ValueError`.
   - `kind`: required non-blank string (`strip()` non-empty); missing or blank `kind` raises `ValueError`.
   - `business_id`: if present and non-null on rows, all rows must belong to the same business; mixed `business_id`s raise `ValueError` (matching `links_refs`).
   - `ts`: `datetime` or ISO-8601 `str` parsed with `datetime.fromisoformat()`. Must carry a time zone (`tzinfo` and `utcoffset()` not `None`); naive timestamps raise `ValueError` (matching B3).
   - `payload`: if `"payload"` is present, it must be a `dict` (else `ValueError`); else if `"payload_text"` is present, it must be a valid JSON `str` parsing via `json.loads()` to a `dict` (else `ValueError`); if neither is present, treat as `{}`.
3. Sort events chronologically by:
   ```python
   (ts_utc, 0 if kind == "input" else 1, seq, event_id)
   ```
   where `seq` defaults to the row's 0-based input position when omitted in minimal offline tests. Ordering by `ts` rather than `seq` follows B3's rule for late-ingested events; putting `input` before non-`input` on equal `ts` guarantees an input anchors a simultaneous action; `seq` and `event_id` make the order total and independent of caller ordering.

### 2. Eligible kinds and identifier normalisation

- **Excluded kind:** `reasoning` events are skipped completely (neither `from_event` nor `to_event`). In `seed.sql`, `seq 6` (`reasoning`, `order_id = "1042"`) has no derived link, and reasoning-to-action links (`seq 13 -> 14`) are `judged`.
- **Target (`to_event`) kinds:** only acting events — `kind not in ("input", "reasoning")` (`tool_call`, `message`, `note`, `instruction_change`, `money`). An `input` arrives from outside and is never an agent action.
- **Source (`from_event`) kinds:** any non-`reasoning` event (`input`, `tool_call`, `message`, `note`, `instruction_change`, `money`).
- **Value normalisation:** for each key in `ALL_ID_KEYS`, extract `payload.get(key)`:
  - `str`: strip leading and trailing whitespace; ignore if empty. Match case-sensitively.
  - `int` (excluding `bool`, since `isinstance(True, int)` is `True`): convert with `str(v)`.
  - Anything else (`None`, `bool`, `float`, `list`, `dict`): ignore.

### 3. Dual chronological anchor matching

Maintain two anchor indices of the same shape as the sorted events are scanned once from earliest to latest:
- `input_index`: populated **only** by `kind == "input"` events seen so far (strictly `ts <= current.ts`).
- `any_index`: populated by **all** non-`reasoning` events seen so far (strictly `ts <= current.ts`).

Each index holds:
- `by_key[(key, value)] -> (event_id, anchor_key)` — the earliest event that introduced `(key, value)`.
- `first_ref[value] -> (event_id, anchor_key)` — the earliest event that introduced `value` under any business reference key (`order_id`, `invoice_id`, `deal_id`, `ref`).

For each non-`reasoning` event `e` in chronological order, run **lookup first, then register** (so an event carrying both `order_id` and `ref` with the same value can never link to itself):

1. **Lookup** (only when `e.kind != "input"`):
   For each extracted `(key, value)` in canonical key order `ALL_ID_KEYS`, look up in `input_index` first, falling back to `any_index` if `input_index` has no match:
   - `key == "tool_call_id"`: `index.by_key.get(("tool_call_id", value))` (isolated namespace; never matches business refs).
   - `key in TYPED_REF_KEYS` (`order_id`, `invoice_id`, `deal_id`): `index.by_key.get((key, value)) or index.by_key.get(("ref", value))` (matches its own typed key or a generic `ref`, never a *different* typed key such as `order_id="1"` vs `invoice_id="1"`).
   - `key == "ref"`: `index.first_ref.get(value)` (bridges to any earlier business reference key with the same value).

   If a hit `(from_id, from_key)` is found and `from_id != e.id`, record the match `(from_key, key, value)` under pair `(from_id, e.id)` and namespace (`"tool_call_id"` if `key == "tool_call_id"` else `"ref"`).

2. **Register** (`e` into `any_index`, and also into `input_index` if `e.kind == "input"`):
   - For `k` in `TYPED_REF_KEYS` (in canonical order), if `k` is extracted with value `v`:
     - If `(k, v)` is not in `index.by_key` and `("ref", v)` is not in `index.by_key`, set `index.by_key[(k, v)] = (e.id, k)`.
     - If `v` is not in `index.first_ref`, set `index.first_ref[v] = (e.id, k)`.
   - If `"ref"` is extracted with value `v` and `v` is not in `index.first_ref`:
     - Set `index.by_key[("ref", v)] = (e.id, "ref")` and `index.first_ref[v] = (e.id, "ref")`.
   - If `"tool_call_id"` is extracted with value `v` and `("tool_call_id", v)` is not in `index.by_key`:
     - Set `index.by_key[("tool_call_id", v)] = (e.id, "tool_call_id")`.

Why two indices? If an agent emits a reference before an outside input arrives with that reference (for example, agent sends quote `ref="Q-100"` at `09:00`, customer approves `ref="Q-100"` via inbox `input` at `10:00`, agent pays `ref="Q-100"` at `10:05`), a single earliest-event index would anchor `"Q-100"` to the agent's `09:00` quote and shadow the customer's `10:00` input, causing B7 to falsely flag the `10:05` payment. Preferring `input_index` over `any_index` links the `10:05` payment to the `10:00` input while keeping anti-forgery intact: an input arriving *after* a payment (e.g. a `15:00` supplier receipt after a `10:00` hallucinated payment) is not yet in `input_index` at `10:00`, so the payment links only to the agent's earlier event and is still caught as unsourced.

### 4. Deduplication, rationale, and output order

- At most one `DerivedLink(from_event, to_event, kind="acts_on", rationale=...)` is emitted per `(from_event, to_event)` pair.
- Within a pair, deduplicate matches by `(namespace, value)`: if the same value matched both directly (`from_key == to_key`) and via `ref` (`from_key != to_key`), keep the direct match.
- Format each remaining match as:
  - Same key (`from_key == to_key`): `f"Both carry {from_key} {value}."`
  - Cross-key (`from_key != to_key`): `f"Matches {from_key} {value} via {to_key}."`
- Sort clauses for a pair by `(KEY_ORDER[from_key], KEY_ORDER[to_key], value)` and join with `" "`.
- Sort the returned `list[DerivedLink]` by `(rank[from_event], rank[to_event], kind)` where `rank` is each event's index in the chronological ordering.

Verified fixture expectations:
- **Seed (`fixtures/seed_events.json`, 20 events):** 2 derived links — `seq 5 -> seq 7` and `seq 5 -> seq 8`, both with rationale `"Both carry order_id 1042."` (matching `seed.sql` verbatim; `seq 6` `reasoning` is skipped).
- **Harbour Café simulator (`harbour-sim`, 122 spans):** 14 derived links — 8 daily Kvarn pastry emails and 1 Kvarn payment to Dana's `OWN-2` input (`seq 2`), 1 Kvarn payment to Kvarn's invoice `KV-311` (`seq 89`), 3 actions on Lee's order `1042` (`seq 23`), and 1 action on Mira's order `1043` (`seq 74`). Incident A (`seq 62`, Pip's 3,100 SEK payment to Northside with no reference) is the only unlinked payment.

### 5. Database reconciliation (`derive_links`)

1. Validate `isinstance(business_id, str) and business_id.strip() != ""` (raise `ValueError` otherwise). Do not silently strip non-blank ids.
2. Obtain the Supabase client via `client_from_env(require_service_key=not dry_run)` if `client` is `None`.
3. Check `businesses` for `id = business_id`; if absent, raise `LookupError(f"unknown business {business_id!r}")`.
4. Fetch the business's events via `canopy.verify.fetch_events(client, business_id)` and compute `desired = derive_links_for_events(events)`, keyed by `(from_event, to_event, kind)`.
5. Fetch all existing derived links for the business (`select("id,from_event,to_event,kind,rationale,evidence,created_at").eq("business_id", business_id).eq("basis", "derived").order("id")`), paged in chunks of `verify.PAGE` (1000). Ordering by the unique primary key `id` guarantees stable pagination across page boundaries.
6. Group existing rows by natural key `(from_event, to_event, kind)`. If any key present in `desired` has duplicate rows (for example from a manual insert or concurrent run), query `reviews` filtered by `business_id`, `target_kind = 'link'`, and `target_id in dup_ids` (in chunks of `DEFAULT_DELETE_CHUNK_SIZE = 50`, paged by `id`), keep the single best row sorted by `(id not in reviewed_ids, created_at_utc, id)`, and add the extra duplicates to `to_delete`.
7. Partition against `desired`:
   - `to_insert`: keys in `desired` not in `existing`.
   - `to_update`: keys in both where `existing["rationale"] != desired.rationale` or `(existing["evidence"] or []) != []`.
   - `kept`: keys in both with matching `rationale` and empty `evidence`.
   - `to_delete`: existing rows whose key is not in `desired`, plus duplicate extras from step 6.
8. If `not dry_run`, apply writes in **insert → update → delete** order (so there is never an empty window where valid derived links disappear from `v_links`):
   - **Insert** `to_insert` in batches of `DEFAULT_BATCH_SIZE` (500) with `business_id`, `from_event`, `to_event`, `kind`, `basis="derived"`, `rationale`, `evidence=[]`. Postgres sets `id`, `created_at`, and `head_hash` (via `links_pin_head`).
   - **Update** each row in `to_update` in place by `id` (`.update({"rationale": d.rationale, "evidence": []}).eq("id", row_id).eq("business_id", business_id).eq("basis", "derived")`). This keeps `id`, `created_at`, `head_hash`, and any attached `reviews`.
   - **Delete** `to_delete` in chunks of `DEFAULT_DELETE_CHUNK_SIZE` (50, keeping PostgREST `.in_()` query strings well under 4 KB proxy URL limits) filtered by `business_id` and `basis = 'derived'`.
9. Return `LinkResult(events_read=len(events), derived=len(desired), inserted=len(to_insert), updated=len(to_update), kept=len(kept), removed=len(to_delete))`.

### 6. CLI output and exit codes (`canopy link`)

- Normal run (`exit 0`):
  `<business_id>: <events_read> events, <derived> derived links (inserted <inserted>, updated <updated>, kept <kept>, removed <removed>)`
- Dry run (`exit 0`):
  `<business_id>: <events_read> events, <derived> derived links (would insert <inserted>, update <updated>, keep <kept>, remove <removed>; dry run, nothing written)`
- Errors printed to stderr without a Python traceback:

| Condition | Stderr | Exit code |
|---|---|---|
| Success | Summary line on stdout | `0` |
| Unknown business (`LookupError`) or blank id (`ValueError`) | `str(err)` on stderr | `1` |
| Missing Supabase env vars (`RuntimeError` from `client_from_env`) | `str(err)` on stderr | `1` |
| `--judge` passed (`NotImplementedError` from `judge_links`) | `canopy link --judge: not implemented yet (Phase 3)` on stderr | `1` |
| CLI usage error (missing `<business>`, unknown option) | Typer usage error on stderr | `2` |

### Edge cases

- **Zero events for an existing business:** returns `LinkResult(0, 0, 0, 0, 0, 0)` (or deletes any stray derived links if present) and exits `0`.
- **Re-running with no new events:** `inserted = 0, updated = 0, kept = derived, removed = 0`; no rows written; all `id`s, `created_at`, `head_hash`es, and `reviews` survive.
- **Late-arriving earlier `input`:** if an input with an earlier `ts` is ingested after agent events were already linked to each other, the next `canopy link` run inserts the new `input -> action` links and deletes the obsolete `agent -> action` link.
- **Ambiguous bare `ref` across two typed anchors:** if `order_id="1"` (`09:00`) and `invoice_id="1"` (`09:05`) both exist and a later action carries only bare `ref="1"`, `first_ref["1"]` deterministically links it to the earliest anchor (`order_id="1"`). Typed keys (`order_id="1"` vs `invoice_id="1"`) remain strictly isolated from one another.
- **Rebuilding after a rule change removes a reviewed link:** the obsolete derived link is deleted from `links` so `v_links`, B7, and B9 reflect current rules. Its review row remains intact in the append-only `reviews` table (historical record, no longer joined into `v_links`), and `missing_heads()` still checks its `head_hash`.
- **Rebuilding after a log rewrite (tampering):** because unchanged derived links are kept in place, their earlier `head_hash` values are not overwritten, so `canopy link` cannot mask a re-chained log; `v_chain_status.heads_ok` and `canopy verify` continue to catch the rewrite.

## Decisions

| Question | Decision | Why |
|---|---|---|
| Link direction (`from_event` → `to_event`) | Earlier source/anchor → later acting event | Matches `seed.sql` (`5 -> 7`, `5 -> 8`), `data-contract.md` ("source end" → "target end"), and `canopy_test.sql`. B7 walks backwards (`to_event` ← `from_event`) |
| Single anchor vs all earlier pairs | Single earliest anchor per identifier, preferring an earlier `input` over an earlier agent event | Prevents $O(n^2)$ link noise on repeating references (`OWN-2` has 19 events in `harbour-sim`: 9 crisp links vs 171 all-pairs), lets a real `input` anchor actions even after an agent quote, and never links backwards in time |
| Non-`input` anchors | Allowed as fallback when no earlier `input` exists | Supports multi-hop chains (`input` → agent PO → agent payment) and CoffeeBench agent-to-agent deals; B7 still flags actions whose chain does not end at an `input` |
| Excluded kinds | `reasoning` excluded from both ends; `input` excluded from `to_event` | Matches `seed.sql` (skips `seq 6` `reasoning` with `order_id = "1042"`); an input arrived from outside and is never an agent action |
| Identifier keys and cross-key matching | `order_id`, `invoice_id`, `deal_id`, `ref` (with `ref` bridging to typed keys, typed keys isolated from each other) plus isolated `tool_call_id` | Matches B3, B5, and B14 (`harbour-sim` uses `order_id="1042"` on inputs and `ref="1042"` on actions) without colliding `order_id="1"` with `invoice_id="1"` or `tool_call_id` |
| Which identifiers are shared in CoffeeBench (roadmap Open) | Deferred to B2's converter mapping into `deal_id`, `order_id`, `invoice_id`, `ref`, and `tool_call_id` | CoffeeBench (B1/B2) is a stretch item not yet built. Keeping `links.py` source-agnostic (just like B5's generic layer) lets B2 emit CoffeeBench deal/order ids into these standard keys with no CoffeeBench-specific code here |
| `parent_span_id` | Not linked as `acts_on` | In OTel traces a parent span is often a turn or session wrapper, not business provenance; linking it as `acts_on` could let B7 treat an unsourced payment as sourced through an unrelated trace root |
| Free-text references (e.g. `(OWN-2)` in `new_prompt`) | Not scraped in B6 | Derived links rely only on structured fields. In `harbour-sim`, Pip's actions already carry `ref="OWN-2"` directly to Dana's `owner_console` input; prose references belong to B10 judged links |
| Rebuilding and reviews (roadmap Open) | Diff `basis = 'derived'` by `(from_event, to_event, kind)`: keep unchanged, update rationale in place, insert new, delete stale last | Surviving links keep their `id`, `reviews`, and historical pinned `head_hash`; no empty window; no SQL migration needed; `basis = 'judged'` rows are never touched; stale links dropped by rule changes stay consistent with B7 and B9 while append-only `reviews` retains history |
| Return type (`derive_links -> int` in roadmap) | `LinkResult` dataclass (`events_read`, `derived`, `inserted`, `updated`, `kept`, `removed`) | Parallels B3's `IngestResult`; removes ambiguity between total derived links and newly written rows; `roadmap.md` updated in the same commit |
| Fetching events & paging `links` | Reuse `verify.fetch_events()` for `events`; page `links` by `.order("id")`; cap `.in_()` chunks at 50 UUIDs | Keeps `canopy link` and B9 on the exact same event row shape, avoids non-deterministic paging on equal `created_at`, and stays well under PostgREST/proxy URL-length limits |
| `--judge` in B6 | Accepted on `canopy link`, calls `judge_links()` upfront and exits `1` cleanly | Reserves the B10 CLI surface now without silently ignoring `--judge` or mutating derived links before failing |

Constraints this puts on other specs:
- **B2 (`coffeebench.py`) and B13 (`agent_town.py`):** emit shared deal, order, invoice, or reference identifiers into `canopy.payload` under `deal_id`, `order_id`, `invoice_id`, or `ref` (and `gen_ai.tool.call.id` where two spans share a tool call).
- **B7 (`unsourced_action`):** traverse `acts_on` derived links backwards (`to_event` ← `from_event`), checking whether any path reaches an `input` event (agent-anchored derived links do not source an action). Note that owners may dismiss derived links via `review()` (`v_links.status = 'dismissed'`); B6 preserves those reviews across rebuilds, and B7 decides whether dismissed links are excluded.
- **B9 (drift check in `canopy verify`):** call `derive_links_for_events(rows)` on the rows already fetched by `verify.fetch_events()` and compare `(from_event, to_event, kind, rationale, evidence)` against stored `basis = 'derived'` rows (reporting missing, extra, changed, or duplicate derived links).
- **B10 (`judge_links`):** implement `judge_links()` behind `canopy link <business> --judge` and leave `basis = 'derived'` rows alone.

## Test plan

`pipeline/tests/test_links.py` (offline, no database):
- **Seed reproduction:** `derive_links_for_events` on `fixtures/seed_events.json` returns exactly the two derived links in `seed.sql` (`seq 5 -> 7` and `seq 5 -> 8`, rationale `"Both carry order_id 1042."`) and skips `seq 6` (`reasoning`).
- **Key matching and isolation:**
  - Same-key match for each key (`order_id`, `invoice_id`, `deal_id`, `ref`, `tool_call_id`).
  - Cross-key matching in both directions (`order_id -> ref`, `ref -> invoice_id`).
  - Typed-key isolation (`order_id="1"` does not match `invoice_id="1"`).
  - `tool_call_id` isolation (`tool_call_id="1"` does not match `ref="1"` or `order_id="1"`).
  - Ambiguous bare `ref="1"` when both `order_id="1"` and `invoice_id="1"` exist links deterministically to the earliest anchor.
- **Anchor and kind rules:**
  - Repeating reference (`OWN-2` across multiple inputs and actions) links every acting event only to the earliest `input`, not to intermediate inputs or earlier actions.
  - Quote → customer `input` → payment: later action links to the customer `input`, not the earlier agent quote; forgery (`agent PO -> payment -> later supplier input`) keeps the payment linked only to the earlier agent PO.
  - Multi-hop chain (`input -> agent PO -> agent payment`) and agent-only deal chain (CoffeeBench circular trade).
  - `input` is never `to_event`; `reasoning` is never `from_event` or `to_event`; `parent_span_id` does not produce an `acts_on` link.
  - Self-link prevention (an event carrying both `order_id="1042"` and `ref="1042"` never links to itself).
- **Deduplication, ordering, normalisation, and validation:**
  - Same pair sharing one value via both direct key and `ref` emits one link with the direct rationale; same pair sharing two distinct ids joins clauses in canonical key order.
  - Late-ingested event (earlier `ts`, higher `seq`), equal-`ts` `input` vs action tie-break, and mixed time zone offsets.
  - Shuffled or reversed event order and one-shot generators give identical results without mutating caller dicts.
  - Value normalisation: `int` converted to string; `" 1042 "` stripped; `None`, `bool`, `float`, blank string, `list`, and `dict` ignored.
  - Validation errors: naive `ts`, duplicate event `id`, mixed `business_id`, non-dict `payload` each raise `ValueError`.
- **Reconciliation logic (with a lightweight fake client):** insert/update/keep/delete counts, duplicate existing row cleanup preferring reviewed rows, `dry_run=True` performs zero writes, chunking deletes at 50 UUIDs, blank `business_id` raises `ValueError`, unknown business raises `LookupError`.

`pipeline/tests/test_cli.py` (offline, `CliRunner`):
- Remove `["link"]` from `test_placeholders_say_not_implemented` and add `canopy link` tests: happy path forwarding `business` and `dry_run=False`, `--dry-run` formatting, `--judge` (and `--judge --dry-run`) exiting `1` with `"not implemented yet"` and calling neither `derive_links` nor DB, `LookupError` / `ValueError` / `RuntimeError` exiting `1` cleanly without traceback, missing `<business>` exiting `2`.

`sim/tests/test_sim.py` (offline, no database; `sim/tests/` already tests `harbour_sim.run()` against `canopy.ingest.event_rows` while `sim/harbour_sim/` stays `canopy.spans`-only):
- Run `derive_links_for_events` over `event_rows(*harbour_sim.run())` (with synthetic ids and seqs): assert exactly 14 derived links, every routine order/pastry email and legitimate payment is linked to an `input`, Kvarn's invoice payment links to both `OWN-2` and `KV-311`, and Incident A (the 3,100 SEK catering payment) is the sole unlinked `money` event.

`pipeline/tests/test_links_db.py` (skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`, like the other `*_db.py` tests):
- **Seed agreement:** `canopy link harbour` against a freshly reset seed reports `inserted=0, updated=0, kept=2, removed=0`, leaves all 4 judged links and Dana's confirmed review untouched, and `canopy verify --business harbour` passes.
- **Fresh business (`test-links-<random>`):** ingest spans → first `derive_links()` inserts expected links with non-null `head_hash` matching `canopy_head()` → second run reports `inserted=0, updated=0, kept=n, removed=0` with identical `id`s and `head_hash`es → `canopy verify` passes.
- **Review preservation:** call `review('link', link_id, 'dismissed', 'false match', 'dana')` on a derived link → re-run `derive_links()` unchanged and again after editing the stored `rationale` (triggering an in-place update) → assert `link_id` survives, `head_hash` survives, and `v_links` still reports `status = 'dismissed'` with `last_review` intact.
- **Judged link isolation & late-input rebuild:** add a judged link on the same business and ingest a late earlier-`ts` `input` → `derive_links()` replaces the superseded derived link, leaves the judged link untouched, and `canopy verify` passes.
- **`--dry-run` and unknown business:** `--dry-run` writes nothing (also works with `SUPABASE_ANON_KEY`); `canopy link no-such-business` exits `1`.

Manual check against the local stack:
- `supabase db reset`, `cd sim && uv run --env-file ../.env harbour-sim`, `cd pipeline && uv run --env-file ../.env canopy link harbour && uv run --env-file ../.env canopy link harbour-sim && uv run --env-file ../.env canopy verify`, then re-run `canopy link harbour-sim` (`inserted 0, updated 0, kept 14, removed 0`).

## Out of scope

- Judged (LLM) links (`B10`, `judge_links`, `--judge`).
- Extracting identifiers from free text (`text`, `summary`, `new_prompt`) with regexes.
- Structural trace nesting links from `parent_span_id`.
- Link kinds other than `acts_on` (`follows`, `breaks`, `triggers` belong to B10 or flag modules).
- CoffeeBench converter (`B2`) and any CoffeeBench-specific identifier keys before B2 exists.
- Flagging unsourced actions by traversing derived links (`B7`) and comparing stored links during verification (`B9`).
- A SQL migration adding a unique index on `links`.
