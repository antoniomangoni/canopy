# B3. Ingest

**Item:** [roadmap.md#b3](../roadmap.md)  **Status:** built

## Goal
`ingest(business, spans)` loads any source's spans into the event log, in time order, along with the business, agents and parties they name. Re-running it adds nothing, and the chain verifies afterwards. It is the only way into `events`: the simulator (B14), CoffeeBench (B2) and a real harness all use it.

## Context
- Roadmap item B3. Callers: `harbour-sim` (B14's own command, in `sim/`) and `canopy ingest` (B4, with B2's spans).
- The span model: `pipeline/canopy/spans.py`. The `Business` that travels with the spans: [B14](B14-simulator.md), "How data gets from the simulator to Canopy".
- Schema: `businesses`, `agents`, `parties` and `events`, plus the chain trigger, in [20261205000001_event_log.sql](../../supabase/migrations/20261205000001_event_log.sql), with the canonical hash in [20261205000003_canonical_hash_reviews_heads.sql](../../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql). The database sets `seq`, `recorded_at`, `prev_hash` and `hash`, and refuses updates and deletes.
- What B5 needs in `payload`: [B5](B5-ontology-rules.md), "Constraints this puts on other specs".
- Reused: `client_from_env(require_service_key=True)` in `pipeline/canopy/verify.py` (refuses to fall back to `SUPABASE_ANON_KEY`, since ingest writes). Stub: `pipeline/canopy/ingest.py`.

## Interface

```python
# canopy/spans.py: added beside Span, so a source imports only canopy.spans (B14, rule 2)
PARTY_KINDS = ("owner", "staff", "customer", "supplier", "service")

class Agent(BaseModel):
    id: str; name: str; role: str | None = None; model: str | None = None

class Party(BaseModel):
    id: str; name: str
    kind: Literal["owner", "staff", "customer", "supplier", "service"]

class Business(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str; name: str
    agents: list[Agent]; parties: list[Party]
    # A source may add fields (B14 adds channels and confidential files), by subclassing
    # or passing extra kwargs. Ingest ignores them.

# canopy/ingest.py
@dataclass(frozen=True)
class IngestResult:
    sent: int        # spans given
    inserted: int    # new events written
    skipped: int     # already loaded (same trace and span id)
    late: int        # inserted with a ts earlier than an event already in the log

class IngestError(ValueError):
    """Validation failed; nothing was written.

    .problems is a list[str] with every problem found (e.g.
    "span <span_id>: <rule>: <detail>" or "business <id>: <rule>: <detail>").
    str(err) joins them so CLI failures are immediately readable.
    """
    problems: list[str]

def event_rows(business: Business, spans: Iterable[Span]) -> list[dict]:
    """Validate and map spans to JSON-ready event rows, sorted chronologically by ts.
    ts is serialised as a UTC ISO-8601 string. Pure; does not mutate inputs; raises IngestError."""

def ingest(business: Business, spans: Iterable[Span], client=None,
           batch_size: int = 500) -> IngestResult:
    """Upsert the business, agents and parties, then append the events.
    Raises ValueError if batch_size < 1, before any write."""
```

- New migration `20261205000005_ingest_events.sql`: the function `ingest_events(p_business_id text, p_events jsonb) returns table (inserted int, late int)`, declared `security invoker` with `set search_path = public`. Revoke execute explicitly from `public, anon, authenticated` (Supabase default privileges grant execute to `anon` and `authenticated` separately from `public`), and grant execute only to `service_role`.
- Tables: writes `businesses`, `agents` and `parties` (upsert), and `events` (insert only, through `ingest_events`). Reads nothing else.
- No CLI here. `canopy ingest` is B4; `harbour-sim` is B14's.

### Span to event row

| Event column | From the span | Rule |
|---|---|---|
| `business_id` | `business.id` | Non-empty (after stripping whitespace) |
| `agent_id` | `gen_ai.agent.id` | Required non-empty string; must be an agent of `business` |
| `ts` | `start_time` | Must carry a time zone (`tzinfo` and `utcoffset()` not `None`); serialised as UTC ISO-8601 |
| `kind` | `canopy.kind` | Must be in `KINDS` |
| `model` | `gen_ai.response.model`, else `gen_ai.request.model` | String when set; null when neither is set; must be null when `kind == "input"` (matches `data-contract.md`) |
| `to_agent_id` | `canopy.to_agent` | Must be an agent of `business`; cannot be set together with `to_party_id` |
| `to_party_id` | `canopy.to_party` | Must be a party of `business`; cannot be set together with `to_agent_id` |
| `entry_point` | `canopy.entry_point` | Non-empty string if and only if `kind == "input"`; null/absent otherwise |
| `origin_party_id` | `canopy.origin` | Set if and only if `kind == "input"`; must be a party of `business` |
| `otel_trace_id`, `otel_span_id` | `trace_id`, `span_id` | Non-empty (after stripping whitespace); `(trace_id, span_id)` unique within the spans given |
| `payload` | see below | |

`Span.name` and `Span.end_time` are not stored (`canopy.summary` replaces `name`; no view or rule reads `end_time`).

`payload` is a shallow copy of the span's `canopy.payload` dict (default `{}` when absent or `None`; any other type is an error, and the caller's dict is never mutated), with these keys added:
- `summary`: `canopy.summary`, required non-empty string (after stripping whitespace);
- `tool`: `gen_ai.tool.name`, when set (must be a non-empty string);
- `tool_call_id`: `gen_ai.tool.call.id`, when set (must be a non-empty string);
- `parent_span_id`: `parent_span_id`, when set (must be a non-empty string);
- `attributes`: every span attribute outside the twelve consumed keys (`gen_ai.agent.id`, `canopy.kind`, `gen_ai.response.model`, `gen_ai.request.model`, `canopy.to_agent`, `canopy.to_party`, `canopy.entry_point`, `canopy.origin`, `canopy.summary`, `gen_ai.tool.name`, `gen_ai.tool.call.id`, `canopy.payload`), when there are any. No span attribute a source sends is dropped. Consumed attributes explicitly set to `None` are treated as unset and are not copied into `attributes`. (When both `gen_ai.response.model` and `gen_ai.request.model` are set, `model` takes `gen_ai.response.model` and `gen_ai.request.model` is not duplicated into `attributes`.)

A `canopy.payload` that already uses one of these five keys is an error. The assembled `payload` (including `attributes`) must be Postgres-safe plain JSON: every dict key (recursively) must be a `str`, `json.dumps(payload, allow_nan=False)` must succeed (refusing NaN, infinity, datetimes and other objects), and no string anywhere in the row or payload may contain a NUL byte (`\x00`), which Postgres rejects in `text` and `jsonb`.

The columns `seq`, `recorded_at`, `prev_hash`, `hash` and `id` never appear in a row.

## Behaviour

`event_rows(business, spans)`:
1. Check the business: `business.id` and `business.name` non-empty; every agent and party `id` and `name` non-empty; agent ids unique; party ids unique; no NUL bytes in business, agent or party strings.
2. Iterate `spans` once (supporting one-shot generators), checking every span against the mapping table above, and collect every problem rather than stopping at the first. Each problem names the span id (or business id) and the rule it broke. Any problem raises `IngestError` with the full list.
3. Sort by the span's `start_time` (`datetime`, so mixed time zone offsets sort chronologically rather than lexicographically), keeping the given order for equal times (a stable sort), and serialise `ts` as a UTC ISO-8601 string. A source that emits several spans at the same moment keeps its own order.

`ingest(business, spans)`:
1. Check `batch_size >= 1` (raise `ValueError` otherwise), then call `event_rows()`. On error, nothing is written.
2. Obtain the Supabase client with `client_from_env(require_service_key=True)` if `client` is `None`. Upsert the business row (`id`, `name`, `on_conflict="id"`), then its agents (`on_conflict="business_id,id"`, skipped if empty), then its parties (`on_conflict="business_id,id"`, skipped if empty). An existing name, role, model or kind is overwritten by the source's. Agents and parties not in `business` are left alone: they may have events.
3. Send the rows to `ingest_events` in batches of `batch_size`, in order (`rpc("ingest_events", ...).execute().data[0]` returns `{"inserted": ..., "late": ...}`). Sum the counts it returns.
4. Return `IngestResult`, with `sent = len(rows)` and `skipped = sent - inserted`.

`ingest_events(p_business_id, p_events)`, in one transaction per call:
1. Validate `p_business_id` is non-empty and `p_events` is a JSON array (`jsonb_typeof(p_events) = 'array'`).
2. Take the business's chain lock (`pg_advisory_xact_lock(hashtext('canopy:' || p_business_id))`, the trigger's own lock), so a batch is contiguous in `seq` even when two ingests run at once.
3. Note the latest `ts` already in the business's log (`select max(ts) from events where business_id = p_business_id`).
4. For each element, in array order: require non-empty `otel_trace_id` and `otel_span_id` (raise `23502` if null or blank) and a JSON object `payload` (`jsonb_typeof(v_elem->'payload') = 'object'`). Insert with `business_id = p_business_id` (ignoring any `business_id`, `id`, `seq`, `recorded_at`, `prev_hash` or `hash` key in the element) and only the columns in the mapping table, `on conflict (business_id, otel_trace_id, otel_span_id) do nothing`. If a row was inserted (`row_count = 1`), increment `inserted`, increment `late` if `v_latest_ts is not null and v_ts < v_latest_ts`, and advance `v_latest_ts` when `v_ts` is newer.
5. Return the two counts.

Edge cases:
- **A span already loaded** (same business, trace id and span id) is skipped, even if its content differs. The record keeps the first version. Detecting a changed re-send is out of scope.
- **A span older than events already loaded** is inserted at the end of the log, so its `seq` follows insertion and its `ts` is out of order. It is counted in `late`. The record says when Canopy learned of it (`recorded_at`), and refusing it would lose it. Rules where time order matters (B7, B8) order by `ts`, not `seq`.
- **A failure partway** (the network, a constraint) keeps the batches already committed, since events cannot be deleted. Running again resumes, because loaded spans are skipped. The error is raised as is.
- **No spans**: the business, agents and parties are still upserted; the result is all zeros.
- **A business whose id is already used by another source** gets the new spans appended to the same chain. Sources pick distinct ids (the simulator uses `harbour-sim`, the seed `harbour`).

## Decisions

| Question | Decision | Why |
|---|---|---|
| Batch size | 500 events per call, a parameter | One transaction and one round trip per batch. CoffeeBench runs have thousands of spans; 500 keeps a request well under PostgREST's size limits |
| How rows are inserted | Through `ingest_events`, a SQL function, not a PostgREST bulk insert | A bulk insert does not promise to process rows in array order, and `seq` follows insertion order. The function loops in order, holds the chain lock for the batch, and can only write the allowed columns |
| How the business row is created | Upserted from the `Business` the source passes, with its agents and parties, before any event | Events reference them by foreign key. The source is the only one that knows the cast |
| Spans older than the log | Appended, counted as `late`, never refused | The chain records arrival order; the event keeps its own `ts`. Losing data is worse than an out-of-order `seq` |
| The signature `ingest(business_id, spans) -> int` | `ingest(business: Business, spans) -> IngestResult` | Agents and parties travel with the spans (B14). The counts beyond `inserted` are what `harbour-sim` and the tests report |
| Where `Business` lives | `canopy.spans`, beside `Span` | Sources may import only `canopy.spans` (B14, rule 2) |
| Validation | All of it before any write; every problem reported | A half-loaded run cannot be removed from an append-only log |
| Span attributes Canopy does not map | Kept under `payload.attributes` | The record should hold what the source said. `canopy.is_commitment` lands there too and is not read (B5) |
| `Span.name` and `Span.end_time` | Not stored | `canopy.summary` is Canopy's label and no view or rule reads `end_time`; avoids adding reserved payload keys |
| `model` on `input` spans | Refused | Matches `data-contract.md` ("Null for inputs") and catches converters that tag inputs with an agent model |
| Both `to_agent` and `to_party` set | Refused | `v_graph_edges` picks `to_agent_id` first and would silently hide `to_party_id` |
| `Business` extra fields | `ConfigDict(extra="allow")` | Works whether a source subclasses `Business` or passes extra kwargs directly (B14's channels and confidential files) |
| Service key enforcement | `client_from_env(require_service_key=True)` | `verify.py`'s default falls back to `SUPABASE_ANON_KEY`, which would fail obscurely on writes |
| Who writes `payload.text` and `direction` | The source. Ingest copies `canopy.payload` unchanged | Ingest does not guess which field is the body. B5 reads `text`, `direction` and the reference keys |
| Re-sent span with different content | Skipped silently | The first version is the record. Comparing contents means reading back every payload; not worth it for the prototype |

Constraints this puts on sources (B2, B14):
- The body an agent wrote (a message, a note, an email body) goes in `canopy.payload.text`. B14's `send_email` row in "Tools and the spans they make" now says `text`, not `body`.
- Money spans set `direction` (`in` or `out`) when it is not out, and put an order, invoice or deal id under `order_id`, `invoice_id`, `deal_id` or `ref`.
- Input spans do not set `gen_ai.request.model` or `gen_ai.response.model`.
- Confidential file reads mark `confidential: true` in `canopy.payload` (so B8 can detect disclosure without a separate table).
- Ids are deterministic, so a re-run gives the same trace and span ids.

## Test plan

`pipeline/tests/test_smoke.py`:
- `spans.PARTY_KINDS` matches the `parties.kind` CHECK constraint in migration 1.

`pipeline/tests/test_ingest.py` (no database), on a small `Business` and a dozen synthetic spans:
- Mapping: each column in the table; `model` prefers the response model and omits `gen_ai.request.model` from `attributes`; `tool`, `tool_call_id`, `parent_span_id` and unmapped `attributes` land in `payload`; an empty `attributes` is left out; explicit `None` consumed attributes are treated as unset; `Business` preserves extra fields; input `Span.attributes["canopy.payload"]` is not mutated.
- Validation, one case each: unknown agent, unknown `to_agent`, unknown `to_party`, both `to_agent` and `to_party` set, unknown origin, missing/empty/whitespace/non-string summary, input without entry point, input without origin, non-input with entry point, non-input with origin, input with `model` set, unknown kind, naive `ts`, empty/whitespace trace or span id, two spans with the same `(trace_id, span_id)`, non-dict `canopy.payload`, reserved payload key, `NaN` and `Infinity` in payload, NUL byte (`\x00`) in string/payload, non-string dict key in payload, duplicate agent ids, duplicate party ids, empty business/agent/party id or name, `batch_size <= 0`. A run with three problems reports all three in `err.problems` and `str(err)`.
- Order: spans given shuffled come out sorted chronologically by `ts`, including mixed time zone offsets; equal times keep their given order; one-shot generators work; empty `spans` gives `[]`.
- No row has `seq`, `recorded_at`, `prev_hash`, `hash` or `id`.
- Determinism: the same input gives equal rows.

`pipeline/tests/test_ingest_db.py` (marked `db`, skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`). Each test uses a fresh business id (`test-ingest-<random>`), since events cannot be deleted; `supabase db reset` clears them.
- A first run inserts every span, with `seq` 1…n in `ts` order although the spans were given shuffled; the business, agents and parties exist.
- A second run returns `inserted = 0`, `skipped = n`.
- `canopy.verify.verify(business_id)` is ok afterwards.
- With `batch_size=3`, the result and the order are the same.
- A later run with one span older than the log: inserted at the end, `late = 1`, chain still ok.
- An empty `spans` run upserts the business, agents and parties and returns `IngestResult(0, 0, 0, 0)`.
- A run that fails validation writes nothing: no business row, no events.

`supabase/tests/canopy_test.sql`, using `harbour` and rolled back:
- `ingest_events` inserts rows in array order (their `seq` follows the array) and returns the counts.
- The same call again inserts 0.
- A row whose `ts` is before the seed's last event counts as late.
- Forged `seq`, `hash`, `prev_hash`, `recorded_at`, `id` and mismatched `business_id` keys in an element are ignored; the trigger's values and `p_business_id` stand.
- A null or blank `otel_trace_id` or `otel_span_id` raises `23502`.
- `anon` and `authenticated` cannot execute `ingest_events`; `service_role` can.

Manual: `cd sim && uv run harbour-sim`, then `canopy verify --business harbour-sim`, then `harbour-sim` again reports 0 inserted.

## Out of scope
- The CLI commands and the spans file format: B4. A JSONL file whose first line is the `Business` is the obvious choice.
- Classification, links and flags: B5–B8. Ingest never writes `classifications`.
- Storing channels, channel membership and which files are confidential. The `disclosure` flag (B8) needs to know a file is confidential; the simplest route is for the source to mark it on the `read_file` span's payload, which ingest keeps.
- Removing or renaming agents and parties.
- Detecting a re-sent span whose content changed.
- Streaming from a live OTel collector; spans arrive as a list.
