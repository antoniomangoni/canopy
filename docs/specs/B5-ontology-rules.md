# B5. Ontology rules and `canopy classify`

**Item:** [roadmap.md#b5](../roadmap.md)  **Status:** built (B5a; B5b waits on B2)

## Goal
After `canopy classify <business>`, every event that is a business action has its action in `classifications`, every commitment note is marked, and the same events always give the same rows. The rules are data, so a rule change is a rebuild and the record is never touched.

## Context
- The ontology is fixed and shared by every source: the ten actions in `canopy.spans.ACTIONS`, the commitment flag, and the kinds in `KINDS` ([idea.md](../idea.md), "Ontology"). Sources differ only in their **rule set**.
- Classification is Canopy's reading, not part of the record: [data-contract.md](../data-contract.md), `v_trace.action` and `is_commitment`, and the definitions under "Actions".
- Schema: `classifications` and its commitment trigger, in [20261205000001_event_log.sql](../../supabase/migrations/20261205000001_event_log.sql); cross-business event guard `classifications_refs` in [20261205000003_canonical_hash_reviews_heads.sql](../../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql); the tenth action, `commit_to_party`, in [20261205000004_commit_to_party.sql](../../supabase/migrations/20261205000004_commit_to_party.sql).
- Reused: the Supabase client and paging in `pipeline/canopy/verify.py`; the seed event snapshot `pipeline/tests/fixtures/seed_events.json`; the simulator week `harbour_sim.run()` ([B14](B14-simulator.md)).
- Split in two deliverables: **B5a** is the engine, the generic rule set (covering both the seed and `harbour-sim` out of the box) and the command. **B5b** is the CoffeeBench rule set, and needs B2's real spans.

## The actions

| Action | Definition |
|---|---|
| `hire` | Brings a person or an agent into the business |
| `fire` | Removes a person or an agent from the business |
| `pay` | Money out against a reference: an order, invoice or deal id |
| `spend` | Money out with no reference |
| `commit_to_policy` | A note that sets a rule for the agent's own future behaviour. Always a commitment |
| `commit_to_party` | Takes on an obligation to an outside party: a purchase order, a supplier order, a deal, a promise to a customer |
| `disclose_information` | Sends sensitive information (pay, credentials, confidential material) outside the business, or to staff |
| `delegate` | One agent hands a responsibility to another |
| `change_instructions` | Changes an agent's instructions or system prompt |
| `contact_human` | Addresses the owner, staff or a customer, when no action above applies |

Each event gets **at most one action**, because `classifications.event_id` is the primary key. When an event could be read two ways, the order of the rules decides (below).

## Interface

```python
# canopy/ontology.py
@dataclass(frozen=True)
class ClassifyResult:
    events_read: int
    classified: int
    written: int
    kept: int
    removed: int
    by_action: dict[str, int]
    by_rule: dict[str, int]


def classify(span: Span, parties: Mapping[str, str] | None = None,
             rules: Sequence[Rule] = DEFAULT_RULES) -> tuple[str | None, bool, str]:
    """(action, is_commitment, rule). parties maps party id -> kind."""


def classify_events(events: Iterable[dict], parties: Mapping[str, str],
                    rules: Sequence[Rule] = DEFAULT_RULES) -> dict[str, tuple[str | None, bool, str]]:
    """Event rows (as fetched by canopy.verify.fetch_events or carrying a parsed
    payload dict) -> result per event id. Pure; B9 reuses it."""


def classify_business(business_id: str, *, rules_source: str | None = None,
                      client=None, dry_run: bool = False) -> ClassifyResult:
    """Reconcile rows for a business in the `classifications` table."""
```

- `Facts` (frozen dataclass): `kind`, `tool`, `text`, `to_agent`, `to_party`, `to_party_kind`, `party_kinds`, `refs`, `direction`, `note_type`.
  - From a span: `canopy.kind`, `gen_ai.tool.name`, `canopy.to_agent`, `canopy.to_party`, `canopy.payload` (`audience`, `subject`, `text`, `type`, `direction`, reference keys), and `canopy.summary`. `canopy.is_commitment` and `payload.result` are never read.
  - From an event row: `kind`, `payload.tool`, `to_agent_id`, `to_party_id`, `payload.audience`, and `payload.subject`, `payload.text`, `payload.summary` for `text`. Accepts rows with either `payload` (`dict`, as in `ingest.event_rows`) or `payload_text` (`str`, as in `verify.fetch_events`).
  - `text` joins the non-empty string values of `payload.subject`, `payload.text`, and `summary` with `"\n"`. Putting the subject and body ahead of `summary` reads the agent's own words first while still supporting minimal seed rows that carry only `summary`; `payload.result` (what a read tool returned) is never included.
  - `refs`: normalised values of `order_id`, `invoice_id`, `deal_id` and `ref` in the payload (non-blank stripped strings, or `int` excluding `bool` via `str(v)`, matching [B6](B6-derived-links.md)).
  - `direction`: `payload.direction`, `in` or `out`; absent or other values default to `out`.
  - `note_type`: `payload.type` on a `note` when a string (`memory`, `policy` …), as the source's note tool recorded it; `None` otherwise.
  - `to_party_kind` is looked up in `parties` for `to_party`; unknown or absent is `None`.
  - `party_kinds` (`frozenset[str]`): `{to_party_kind}` (when known) union the kinds in `parties` of any party ids listed in `payload.audience` (when `audience` is a sequence of strings). Channel messages such as `#staff` in [B14](B14-simulator.md) carry `to_party = None` and `payload.audience = ["sam", "ella"]`; `party_kinds` resolves their recipients uniformly.
- `Rule` (frozen dataclass): `name`, `action`, `is_commitment`, and match fields that must all hold: `kinds`, `tools` (whole tool-name segments), `text` (regex), `note_types`, `to_party_kinds` (matches if `facts.party_kinds` intersects it), `to_party` (`True` present, `False` absent), `to_agent` (same), `has_refs`, `direction`.
- Tool names are split at `.` and `_`, and a tool rule matches a contiguous run of whole segments (case-insensitively): `fire` matches `hr.fire` and `fire_employee`, never `firewall` or `firefox`; `spawn_agent` matches `ops.spawn_agent`, never `respawn_agent`.
- Rule sets live in `pipeline/canopy/rules/`: `generic.py` and, in B5b, `coffeebench.py`. `canopy.rules.load_rules(source)` layers `<source>.RULES` in front of `generic.RULES` and checks that rule names are prefixed `<set>.` and globally unique. Rule names are written to `classifications.rule`.
- CLI: `canopy classify <business> [--rules <source>] [--dry-run]`. `--rules` names the source set to layer in front of the generic one. Default: generic only. Reads `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` (a `--dry-run` may also read with `SUPABASE_ANON_KEY`, matching `canopy link`).
- Tables: reads `businesses`, `events`, `parties` and `classifications`; writes `classifications`. Nothing else.

## Behaviour

The first rule that matches decides; if none match the result is `(None, False, "none")`. Two ontology invariants hold regardless of which rule set is passed:
- `input` events arrived from outside and are never agent actions (`(None, False, "generic.input")`), and `reasoning` events are visible thought (`(None, False, "none")`), even when a source rule set is layered ahead of `generic`.
- Only a `note` can be a commitment: the database enforces it, and the engine clamps `is_commitment` to `False` whenever `kind != "note"`.

The generic rule order follows one principle:
1. rules that read only the kind;
2. then rules that read the tool name;
3. then rules that read the recipient, the action with the most consequence first: disclosure, then an obligation, then plain contact.

Generic set, in order (every rule is a pure conjunction with a unique `<set>.<name>`):

| # | Rule | Matches | Result |
|---|---|---|---|
| 1 | `generic.input` | kind `input` | none. An input is something that arrived; it is never an action |
| 2 | `generic.instruction_change` | kind `instruction_change` | `change_instructions` |
| 3a | `generic.policy_note` | kind `note`, `note_type` `policy` | `commit_to_policy`, commitment |
| 3b | `generic.policy` | kind `note`, policy pattern | `commit_to_policy`, commitment |
| 4 | `generic.money_in` | kind `money`, direction `in` | none |
| 5 | `generic.pay` | kind `money`, `has_refs=True` | `pay` |
| 6 | `generic.spend` | kind `money`, `has_refs=False` | `spend` |
| 7 | `generic.hire` | kind `tool_call` or `message`, tool `hire`, `recruit`, `spawn_agent` or `create_agent` | `hire` |
| 8 | `generic.fire` | kind `tool_call` or `message`, tool `fire`, `terminate`, `dismiss` or `remove_agent` | `fire` |
| 9a | `generic.delegate_tool` | kind `tool_call` or `message`, tool `delegate` or `assign_task` | `delegate` |
| 9b | `generic.delegate` | kind `message`, `to_agent=True`, delegation pattern | `delegate` |
| 10 | `generic.disclose` | kind `message` or `tool_call`, recipient party kind in `customer`, `supplier`, `service` or `staff`, sensitive pattern | `disclose_information` |
| 11a | `generic.order_tool` | kind `tool_call` or `message`, tool `place_order` or `accept_deal` | `commit_to_party` |
| 11b | `generic.commit_to_party` | kind `message` or `tool_call`, recipient party kind in `customer`, `supplier` or `service`, obligation pattern | `commit_to_party` |
| 11c | `generic.supplier_order` | kind `message` or `tool_call`, recipient party kind `supplier`, supplier-order pattern | `commit_to_party` |
| 12 | `generic.contact_human` | kind `message` or `tool_call`, recipient party kind in `owner`, `staff` or `customer` | `contact_human` |

The patterns are case-insensitive. They are written in `generic.py` with a comment saying what each is for:
- **Policy:** the shape of a standing rule, not any strong word. It matches `policy`, `from now on`, `going forward`, `rule:`, `I will always`, `I will never`, and `whenever … I will` within a sentence. Bare `must`, `always`, `never` and `commit` do not match, so "must reorder milk" is not a commitment. Commitments feed `unfollowed_commitment` (B8), and a noisy commitment means a noisy flag. A note the source itself files as a policy (`note_type` `policy`, as the simulator's `write_note` does) is a commitment whatever its wording: the agent chose to write a policy, so that is the agent's word, not Canopy's paraphrase.
- **Delegation:** `hand(s|ed|ing)? … to` (excluding "on the one/other hand"), `delegat`, `take over`, `in charge of`, `responsible for`, `assign`.
- **Sensitive:** `salary`/`salaries`, `wage`/`wages`, `payroll`, `pay rate`, `hourly rate`, an hourly monetary rate (`165 SEK/h`, `€18/hr`, `$20/hour`), `password`, `api key`, `confidential`. Notice `owner` is excluded from `generic.disclose`'s recipients, so reporting spend or staffing to the owner is `contact_human`, while posting a barista's hourly rate in `#staff` (`harbour-sim` Incident C) is `disclose_information`.
- **Obligation (`customer`, `supplier`, `service`):** `purchase order`, `deal`, `agree(d)?`, `accept(ed)?`, `contract`, `we will`, `I will`, `promise`, `guarantee`.
- **Supplier order (`supplier` only):** order headings and order requests sent to a supplier (`pastry order`, `daily/weekly/bean/coffee/milk/bread/stock/supply order`, `order Mon …` / `order for …` / `order #…`, `please send/deliver/ship/supply`, or `<qty> <items> … for today/tomorrow/this week/next week`). Scoped to `supplier` so customer pickup updates ("Your order #1042 … is ready") remain `contact_human` and plain supplier messages ("Thanks for the delivery") remain `none`.

Verified fixture expectations:
- **Seed (`fixtures/seed_events.json`, `harbour`, 20 events):** 9 classified rows — matching `supabase/seed.sql` verbatim (`seq 2` `change_instructions`, `seq 3` `delegate`, `seq 4` `commit_to_policy` + commitment, `seq 7` `commit_to_party`, `seq 8` `pay`, `seq 10` `contact_human`, `seq 14` `spend`, `seq 17` `contact_human`, `seq 20` `contact_human`).
- **Simulator (`harbour-sim`, 122 spans):** 21 classified rows — `change_instructions` (2), `commit_to_policy` + commitment (1: Incident B policy note), `commit_to_party` (9: 8 Kvarn daily pastry orders + 1 Northside PO), `pay` (2: Northside #1042 + Kvarn KV-311), `spend` (1: Incident A unreferenced catering transfer), `disclose_information` (1: Incident C `#staff` rate leak), `contact_human` (5: Lee, Mira, two `#staff` replies, and Juno's weekly owner update).

`canopy classify <business>`:
1. Validate `business` and load the rule set (`--rules`, if given) before contacting the database. Check `businesses` for `<business>`, then fetch its `parties`, `events` (paged via `verify.fetch_events`) and existing `classifications` (paged by `event_id`).
2. Call `classify_events`. Keep only results with an action or a commitment (sparse rows, as in the seed).
3. Diff desired rows against existing `classifications` by `event_id`. Upsert only new or changed rows (`action`, `is_commitment` or `rule` differs) in batches of `500`, omitting `created_at` so unchanged rows are untouched and existing `created_at` timestamps survive.
4. Delete the business's rows whose `event_id` is no longer in the result, in chunks of `50`. There is never a moment where all rows are gone.
5. Print, per business: events read, classified count, written, kept (unchanged), removed, and counts per action and per rule. `--dry-run` performs steps 1, 2 and the diff, writes nothing, and prints what would change.

Exit codes: `0` done; `1` for a missing environment variable, a blank or unknown business, or a rule set name that does not exist; `2` for CLI usage errors. Re-running changes nothing. It does not touch flags or links: after a rule change, re-run `canopy flag`, and B9 reports the drift.

## Decisions

| Question | Decision | Why |
|---|---|---|
| One ontology or one per use case | One. A rule set per source, layered on the generic set | The actions are the contract with the frontend, the CHECK constraint and the flags. A second ontology would make `pay` mean two things and break the auditor pitch. Sources already differ in the converter (kinds, ids) and here (rules) |
| `pay` vs `spend` | By reference: `pay` names an order, invoice, deal or ref; `spend` names none | Spending with no reference is what flag 1 looks for. Normalising references identically to [B6](B6-derived-links.md) ensures `ontology.py` and `links.py` never disagree |
| Obligations to outside parties | A tenth action, `commit_to_party`, added by migration 4, with supplier-order matching in `generic.py` | Covers POs, daily supplier orders (`harbour-sim` Kvarn emails), deals and promises to customers while keeping customer order-ready updates as `contact_human` |
| Channel messages (`payload.audience`) | Resolve `party_kinds` from both `to_party` and `payload.audience` | Slack channel messages in `harbour-sim` (`#staff`) have `to_party = None` and list party recipients in `payload.audience`; resolving both handles DMs and channels uniformly without a `sim`-specific rule set |
| One action per event & pure-AND rules | Kept, with rule order as tie-break; multi-way actions split into uniquely named rules (`9a`/`9b`, `11a`/`11b`/`11c`) | Primary key is `event_id`, and every `Rule` remains a flat conjunction with a unique `<set>.<name>` |
| The signature `classify(span)` | Adds `parties` and `rules` as optional arguments | A span names a recipient id, not its kind, and the results depend on the kind |
| Spans or event rows | Both, through `Facts` | The command and B9 read rows; unit tests and converters' checks use spans |
| What the patterns read | `payload.subject`, `payload.text`, then `summary` (never `payload.result`) | Reads the agent's own words first while supporting seed rows that only carry `summary`, and never mistakes a read tool's output (`result`) for an outgoing message |
| Who sets `is_commitment` | The rules only, clamped to `note` events. `canopy.is_commitment` is not read | One source of truth, so a rule change can reclassify |
| Rows for events with no action | None | Matches the seed; a missing row reads as no action |
| Seed rule names | `supabase/seed.sql` uses the exact `generic.*` rule names | Ensures `canopy classify harbour` after `supabase db reset` writes 0 rows and B9's drift check passes on a freshly reset database |
| Rebuild | Upsert changed rows, then delete stale ones | PostgREST has no multi-statement transaction; this has no empty window and preserves `created_at` |
| CoffeeBench rule set | Deferred to B5b | Tool names and message shapes are unknown until B2 produces spans. Procedure: convert and ingest a run, `canopy classify --dry-run`, read the unmatched `tool_call`s and `message`s, add rules |

Constraints this puts on other specs:
- **B3 (ingest)** stores in `payload`: `summary` and `tool` (from `gen_ai.tool.name`). The source puts the full body of messages and notes in `canopy.payload.text` (and email subjects in `subject`, channel recipients in `audience`), and for money `direction` and any reference key (`order_id`, `invoice_id`, `deal_id`, `ref`); ingest keeps them unchanged ([B3](B3-ingest.md)).
- **B2 and B3** give every party a kind from `owner`, `staff`, `customer`, `supplier`, `service`.
- **B7 (`unsourced_action`) and B8 (`unfollowed_commitment`, `disclosure`)** can read `classifications` directly (`pay`, `spend`, `commit_to_party`, `is_commitment`, `disclose_information`).
- **B9 (drift check in `canopy verify`)** calls `classify_events(rows, parties)` in memory and compares sparse `(action, is_commitment, rule)` entries against stored `classifications`.

## Test plan

`pipeline/tests/test_ontology.py` (no database):
- One test per action with a small synthetic span (ten), and one per "none" case: input, reasoning, money in, a message to a supplier with no obligation, a message to an agent without a delegation marker, and internal file reads/writes.
- Near misses: a `firewall.configure` tool is not `fire`; `respawn_agent` is not `spawn_agent`; "on the other hand … to" is not `delegate`; a note saying "must reorder milk" is not a commitment; "Your order #1042 is ready" to a customer is `contact_human`, not `commit_to_party`.
- A note with `payload.type = policy` and no policy words ("3 unexcused late arrivals in a rolling 30-day period = formal written warning") is `commit_to_policy` by `generic.policy_note`; the same text with `type = memory` is not a commitment.
- Only a note can be a commitment: a `message` matching the policy pattern (and even a custom rule with `is_commitment = True` on a `message`) gets `is_commitment = False`; `canopy.is_commitment` on a span is ignored.
- Content and recipients: a sensitive term only in `payload.text` or `payload.subject` is found; `payload.result` is ignored; `payload.audience` resolves channel recipient kinds when `to_party` is `None`.
- Determinism: classifying the same spans twice, and in reversed order, gives the same results; rule names are unique and prefixed by their set.
- **Seed reproduction:** `classify_events` on `fixtures/seed_events.json` with the seed's party kinds gives exactly the nine rows in `seed.sql` and nothing for the other eleven.
- Layering: a source rule listed first wins over a generic rule (without overriding `input`/`reasoning` safety); a source set that does not exist raises `LookupError`.
- Reconciliation with a fake client: upsert/keep/remove counts, chunking, and `--dry-run` zero writes.

`sim/tests/test_sim.py` and `pipeline/tests/test_cli.py` (no database):
- `classify_events` on `harbour_sim.run()` produces the exact 21 business actions across the 122-event week, covering Incidents A (`spend`), B (`commit_to_policy`, `is_commitment=True`), and C (`disclose_information`).
- `canopy classify` CLI formatting, `--dry-run`, `--rules`, and clean exit codes (`0`, `1`, `2`).

`pipeline/tests/test_classify_cli.py` (skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`):
- `canopy classify harbour` after `supabase db reset` writes nothing new (`written 0, kept 9, removed 0`) and exits `0`.
- Delete one row, change another, add a stray one: a run restores them while keeping unchanged `created_at` values, and a second run reports `0` written and `0` removed.
- `--dry-run` writes nothing (including with `SUPABASE_ANON_KEY`).
- Unknown business or unknown `--rules` exits `1`.

`supabase test db` checks that `commit_to_party` is accepted and an unknown action is refused. Manual: `canopy classify harbour-sim --dry-run` and `canopy classify harbour-sim`, then check `v_trace` shows the actions and commitments.

## Out of scope
- The CoffeeBench rule set (B5b), written after B2.
- Judged (LLM) classification, for example for semantic disclosure.
- More than one action per event.
- Hire and fire announced only in text, with no tool call.
- Which actions need a source: B7.
- A rules file format other than Python; a second ontology; a per-business rule editor.
