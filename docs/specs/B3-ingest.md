# B3. Ingest

**Item:** [roadmap.md#b3](../roadmap.md)  **Status:** draft

## Goal
`ingest(business, spans)` loads any source's spans into the event log, in time order, along with the business, agents and parties they name. Re-running it adds nothing, and the chain verifies afterwards. It is the only way into `events`: the simulator (B14), CoffeeBench (B2) and a real harness all use it.

## Context
- Roadmap item B3. Callers: `canopy sim` (B4, with B14's `run()`) and `canopy ingest` (B4, with B2's spans).
- The span model: `pipeline/canopy/spans.py`. The `Business` that travels with the spans: [B14](B14-simulator.md), "How data gets from the simulator to Canopy".
- Schema: `businesses`, `agents`, `parties` and `events`, plus the chain trigger, in [20261205000001_event_log.sql](../../supabase/migrations/20261205000001_event_log.sql), with the canonical hash in [20261205000003_canonical_hash_reviews_heads.sql](../../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql). The database sets `seq`, `recorded_at`, `prev_hash` and `hash`, and refuses updates and deletes.
- What B5 needs in `payload`: [B5](B5-ontology-rules.md), "Constraints this puts on other specs".
- Reused: `client_from_env()` and the paging helper in `pipeline/canopy/verify.py`. Stub: `pipeline/canopy/ingest.py`.

## Interface

```python
# canopy/spans.py: added beside Span, so a source imports only canopy.spans (B14, rule 2)
class Agent(BaseModel):
    id: str; name: str; role: str | None = None; model: str | None = None

class Party(BaseModel):
    id: str; name: str
    kind: Literal["owner", "staff", "customer", "supplier", "service"]

class Business(BaseModel):
    id: str; name: str
    agents: list[Agent]; parties: list[Party]
    # A source may add fields (B14 adds channels and confidential files). Ingest ignores them.

# canopy/ingest.py
@dataclass(frozen=True)
class IngestResult:
    sent: int        # spans given
    inserted: int    # new events written
    skipped: int     # already loaded (same trace and span id)
    late: int        # inserted with a ts earlier than an event already in the log

class IngestError(ValueError):
    """Validation failed; nothing was written. .problems lists every problem found."""

def event_rows(business: Business, spans: Iterable[Span]) -> list[dict]:
    """Validate and map spans to event rows, sorted by ts. Pure; raises IngestError."""

def ingest(business: Business, spans: Iterable[Span], client=None,
           batch_size: int = 500) -> IngestResult:
    """Upsert the business, agents and parties, then append the events."""
```

- New migration `20261205000005_ingest_events.sql`: the function `ingest_events(p_business_id text, p_events jsonb) returns table (inserted int, late int)`. Only `service_role` may execute it.
- Tables: writes `businesses`, `agents` and `parties` (upsert), and `events` (insert only, through `ingest_events`). Reads nothing else.
- No CLI here. `canopy sim` and `canopy ingest` are B4.

### Span to event row

| Event column | From the span | Rule |
|---|---|---|
| `business_id` | `business.id` | |
| `agent_id` | `gen_ai.agent.id` | Required; must be an agent of `business` |
| `ts` | `start_time` | Must carry a time zone |
| `kind` | `canopy.kind` | Must be in `KINDS` |
| `model` | `gen_ai.response.model`, else `gen_ai.request.model` | Null when neither is set |
| `to_agent_id` | `canopy.to_agent` | Must be an agent of `business` |
| `to_party_id` | `canopy.to_party` | Must be a party of `business` |
| `entry_point` | `canopy.entry_point` | Set if and only if the kind is `input` |
| `origin_party_id` | `canopy.origin` | Set if and only if the kind is `input`; must be a party of `business` |
| `otel_trace_id`, `otel_span_id` | `trace_id`, `span_id` | Non-empty; unique within the spans given |
| `payload` | see below | |

`payload` is the span's `canopy.payload` dict, unchanged, with these keys added:
- `summary`: `canopy.summary`, required and non-empty;
- `tool`: `gen_ai.tool.name`, when set;
- `tool_call_id`: `gen_ai.tool.call.id`, when set;
- `parent_span_id`: `parent_span_id`, when set;
- `attributes`: every other span attribute not mapped above, when there are any. Nothing a source sends is dropped.

A `canopy.payload` that already uses one of these five keys is an error. Payload values must be plain JSON: `json.dumps(..., allow_nan=False)` must succeed, so NaN, infinity, datetimes and other objects are refused.

The columns `seq`, `recorded_at`, `prev_hash`, `hash` and `id` never appear in a row.

## Behaviour

`event_rows(business, spans)`:
1. Check the business: agent ids unique, party ids unique.
2. Check every span against the mapping table above, and collect every problem rather than stopping at the first. A problem names the span id and the rule it broke. Any problem raises `IngestError` with the full list.
3. Sort by `ts`, keeping the given order for equal times (a stable sort). A source that emits several spans at the same moment keeps its own order.

`ingest(business, spans)`:
1. `event_rows()`. On `IngestError`, nothing is written.
2. Upsert the business row (`id`, `name`), then its agents, then its parties, on their primary keys. An existing name, role, model or kind is overwritten by the source's. Agents and parties not in `business` are left alone: they may have events.
3. Send the rows to `ingest_events` in batches of `batch_size`, in order. Sum the counts it returns.
4. Return `IngestResult`, with `skipped = sent - inserted`.

`ingest_events(p_business_id, p_events)`, in one transaction per call:
1. Take the business's chain lock (`pg_advisory_xact_lock(hashtext('canopy:' || p_business_id))`, the trigger's own lock), so a batch is contiguous in `seq` even when two ingests run at once.
2. Note the latest `ts` already in the business's log.
3. For each element, in array order: insert it with `business_id = p_business_id` and only the columns in the mapping table, `on conflict (business_id, otel_trace_id, otel_span_id) do nothing`. A null trace or span id raises. If the row was inserted, count it, and count it as late if its `ts` is earlier than the latest seen so far.
4. Return the two counts.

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
| The signature `ingest(business_id, spans) -> int` | `ingest(business: Business, spans) -> IngestResult` | Agents and parties travel with the spans (B14). The counts beyond `inserted` are what `canopy sim` and the tests report |
| Where `Business` lives | `canopy.spans`, beside `Span` | Sources may import only `canopy.spans` (B14, rule 2) |
| Validation | All of it before any write; every problem reported | A half-loaded run cannot be removed from an append-only log |
| Span attributes Canopy does not map | Kept under `payload.attributes` | The record should hold what the source said. `canopy.is_commitment` lands there too and is not read (B5) |
| Who writes `payload.text` and `direction` | The source. Ingest copies `canopy.payload` unchanged | Ingest does not guess which field is the body. B5 reads `text`, `direction` and the reference keys |
| Re-sent span with different content | Skipped silently | The first version is the record. Comparing contents means reading back every payload; not worth it for the prototype |

Constraints this puts on sources (B2, B14):
- The body an agent wrote (a message, a note, an email body) goes in `canopy.payload.text`. B14's `send_email` row in "Tools and the spans they make" now says `text`, not `body`.
- Money spans set `direction` (`in` or `out`) when it is not out, and put an order, invoice or deal id under `order_id`, `invoice_id`, `deal_id` or `ref`.
- Ids are deterministic, so a re-run gives the same trace and span ids.

## Test plan

`pipeline/tests/test_ingest.py` (no database), on a small `Business` and a dozen synthetic spans:
- Mapping: each column in the table; `model` prefers the response model; `tool`, `tool_call_id`, `parent_span_id` and `attributes` land in `payload`; an empty `attributes` is left out.
- Validation, one case each: unknown agent, unknown `to_agent`, unknown `to_party`, unknown origin, missing or empty summary, an input without an entry point, a non-input with an origin, an unknown kind, a naive `ts`, an empty span id, two spans with the same ids, a reserved payload key, a NaN in the payload, duplicate agent ids. A run with three problems reports all three.
- Order: spans given shuffled come out sorted by `ts`; equal times keep their given order.
- No row has `seq`, `recorded_at`, `prev_hash`, `hash` or `id`.
- Determinism: the same input gives equal rows.

`pipeline/tests/test_ingest_db.py` (marked `db`, skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`). Each test uses a fresh business id (`test-ingest-<random>`), since events cannot be deleted; `supabase db reset` clears them.
- A first run inserts every span, with `seq` 1…n in `ts` order although the spans were given shuffled; the business, agents and parties exist.
- A second run returns `inserted = 0`, `skipped = n`.
- `canopy.verify.verify(business_id)` is ok afterwards.
- With `batch_size=3`, the result and the order are the same.
- A later run with one span older than the log: inserted at the end, `late = 1`, chain still ok.
- A run that fails validation writes nothing: no business row, no events.

`supabase/tests/canopy_test.sql`, using `harbour` and rolled back:
- `ingest_events` inserts rows in array order (their `seq` follows the array) and returns the counts.
- The same call again inserts 0.
- A row whose `ts` is before the seed's last event counts as late.
- A `seq` or `hash` key in an element is ignored; the trigger's values stand.
- `anon` cannot execute `ingest_events`.

Manual: after B4, `canopy sim`, then `canopy verify --business harbour-sim`, then `canopy sim` again reports 0 inserted.

## Out of scope
- The CLI commands and the spans file format: B4. A JSONL file whose first line is the `Business` is the obvious choice.
- Classification, links and flags: B5–B8. Ingest never writes `classifications`.
- Storing channels, channel membership and which files are confidential. The `disclosure` flag (B8) needs to know a file is confidential; the simplest route is for the source to mark it on the `read_file` span's payload, which ingest keeps.
- Removing or renaming agents and parties.
- Detecting a re-sent span whose content changed.
- Streaming from a live OTel collector; spans arrive as a list.
