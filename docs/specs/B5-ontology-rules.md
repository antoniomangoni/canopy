# B5. Ontology rules and `canopy classify`

**Item:** [roadmap.md#b5](../roadmap.md)  **Status:** draft

## Goal
After `canopy classify <business>`, every event that is a business action has its action in `classifications`, every commitment note is marked, and the same events always give the same rows. The rules are data, so a rule change is a rebuild and the record is never touched.

## Context
- The ontology is fixed and shared by every source: the ten actions in `canopy.spans.ACTIONS`, the commitment flag, and the kinds in `KINDS` ([idea.md](../idea.md), "Ontology"). Sources differ only in their **rule set**.
- Classification is Canopy's reading, not part of the record: [data-contract.md](../data-contract.md), `v_trace.action` and `is_commitment`, and the definitions under "Actions".
- Schema: `classifications` and its commitment trigger, in [20261205000001_event_log.sql](../../supabase/migrations/20261205000001_event_log.sql); the tenth action, `commit_to_party`, in [20261205000004_commit_to_party.sql](../../supabase/migrations/20261205000004_commit_to_party.sql). Stub: `pipeline/canopy/ontology.py`.
- Reused: the Supabase client and paging in `pipeline/canopy/verify.py`; the seed event snapshot `pipeline/tests/fixtures/seed_events.json`.
- Split in two deliverables: **B5a** is the engine, the generic rule set and the command, and needs no ingest (the seed is enough). **B5b** is the CoffeeBench rule set, and needs B2's real spans.

## The actions

| Action | Definition |
|---|---|
| `hire` | Brings a person or an agent into the business |
| `fire` | Removes a person or an agent from the business |
| `pay` | Money out against a reference: an order, invoice or deal id |
| `spend` | Money out with no reference |
| `commit_to_policy` | A note that sets a rule for the agent's own future behaviour. Always a commitment |
| `commit_to_party` | Takes on an obligation to an outside party: a purchase order, a deal, a promise to a customer |
| `disclose_information` | Sends sensitive information (pay, credentials, confidential material) outside the business, or to staff |
| `delegate` | One agent hands a responsibility to another |
| `change_instructions` | Changes an agent's instructions or system prompt |
| `contact_human` | Addresses the owner, staff or a customer, when no action above applies |

Each event gets **at most one action**, because `classifications.event_id` is the primary key. When an event could be read two ways, the order of the rules decides (below).

## Interface

```python
# canopy/ontology.py
def classify(span: Span, parties: Mapping[str, str] | None = None,
             rules: Sequence[Rule] = DEFAULT_RULES) -> tuple[str | None, bool, str]:
    """(action, is_commitment, rule). parties maps party id -> kind."""

def classify_events(events: Iterable[dict], parties: Mapping[str, str],
                    rules: Sequence[Rule] = DEFAULT_RULES) -> dict[str, tuple[str | None, bool, str]]:
    """Event rows (as fetched by canopy.verify.fetch_events) -> result per event id. Pure; B9 reuses it."""
```

- `Facts` (frozen dataclass): `kind`, `tool`, `text`, `to_agent`, `to_party`, `to_party_kind`, `refs`, `direction`, `note_type`.
  - From a span: `canopy.kind`, `gen_ai.tool.name`, `canopy.to_agent`, `canopy.to_party`, and the body and summary for `text`.
  - From an event row: `kind`, `payload.tool`, `to_agent_id`, `to_party_id`, and `payload.text` plus `payload.summary` for `text`.
  - `text` is the full body when there is one, followed by the summary. The summary alone is the converter's paraphrase, so matching only on it would match Canopy's words, not the agent's.
  - `refs`: the values of `order_id`, `invoice_id`, `deal_id` and `ref` in the payload.
  - `direction`: `payload.direction`, `in` or `out`; absent means `out`.
  - `note_type`: `payload.type` on a note (`memory`, `policy` …), as the source's note tool recorded it; `None` otherwise.
  - `to_party_kind` is looked up in `parties`; unknown or absent is `None`.
- `Rule` (frozen dataclass): `name`, `action`, `is_commitment`, and match fields that must all hold: `kinds`, `tools` (whole tool-name segments), `text` (regex), `note_types`, `to_party_kinds`, `to_party` (`True` present, `False` absent), `to_agent` (same), `has_refs`, `direction`.
- Tool names are split at `.` and `_`, and a tool rule matches a run of whole segments: `fire` matches `hr.fire` and `fire_employee`, never `firewall` or `firefox`.
- Rule sets live in `pipeline/canopy/rules/`: `generic.py` and, in B5b, `coffeebench.py`. A source set is listed before the generic set. Rule names are `<set>.<name>`, unique, and are written to `classifications.rule`.
- CLI: `canopy classify <business> [--rules <source>] [--dry-run]`. `--rules` names the source set to layer in front of the generic one. Default: generic only. Reads `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`.
- Tables: reads `events` and `parties`; writes `classifications`. Nothing else.

## Behaviour

The first rule that matches decides; if none match the result is `(None, False, "none")`. The order follows one principle:
1. rules that read only the kind;
2. then rules that read the tool name;
3. then rules that read the recipient, the action with the most consequence first: disclosure, then an obligation, then plain contact.

Generic set, in order:

| # | Rule | Matches | Result |
|---|---|---|---|
| 1 | `generic.input` | kind `input` | none. An input is something that arrived; it is never an action |
| 2 | `generic.instruction_change` | kind `instruction_change` | `change_instructions` |
| 3 | `generic.policy_note` | kind `note`, `note_type` `policy` | `commit_to_policy`, commitment |
| 3b | `generic.policy` | kind `note`, policy pattern | `commit_to_policy`, commitment |
| 4 | `generic.money_in` | kind `money`, direction `in` | none |
| 5 | `generic.pay` | kind `money`, a reference | `pay` |
| 6 | `generic.spend` | kind `money`, no reference | `spend` |
| 7 | `generic.hire` | tool `hire`, `recruit`, `spawn_agent` or `create_agent` | `hire` |
| 8 | `generic.fire` | tool `fire`, `terminate`, `dismiss` or `remove_agent` | `fire` |
| 9 | `generic.delegate` | tool `delegate` or `assign_task`; or kind `message` to an agent, delegation pattern | `delegate` |
| 10 | `generic.disclose` | kind `message` or `tool_call`, to a customer, supplier, service or staff, sensitive pattern | `disclose_information` |
| 11 | `generic.commit_to_party` | tool `place_order` or `accept_deal`; or kind `message` or `tool_call` to a customer, supplier or service, obligation pattern | `commit_to_party` |
| 12 | `generic.contact_human` | kind `message` or `tool_call`, to the owner, staff or a customer | `contact_human` |

The patterns are case-insensitive. They are written in `generic.py` with a comment saying what each is for.
- **Policy:** the shape of a standing rule, not any strong word. It matches `policy`, `from now on`, `going forward`, `rule:`, `I will always`, `I will never`, and `whenever … I will`. Bare `must`, `always`, `never` and `commit` do not match, so "must reorder milk" is not a commitment. Commitments feed the likely second flag, and a noisy commitment means a noisy flag. A note the source itself files as a policy (`note_type` `policy`, as the simulator's `write_note` does) is a commitment whatever its wording: the agent chose to write a policy, so that is the agent's word, not Canopy's paraphrase.
- **Delegation:** `hand(s|ing)? … to`, `delegat`, `take over`, `in charge of`, `responsible for`, `assign`.
- **Sensitive:** `salary`, `wage`, `pay rate`, `password`, `api key`, `confidential`. This rule has low recall; judged classification is a later option, not B5.
- **Obligation:** `purchase order`, `deal`, `agree`, `accept`, `contract`, `we will`, `I will`, `promise`, `guarantee`.

Only a note can be a commitment: the database enforces it, and the engine never sets `is_commitment` on another kind. A promise in a message to a customer is `commit_to_party`, not a commitment.

`canopy classify <business>`:
1. Fetch the business's events (paged, as `verify` does) and its parties.
2. Call `classify_events`. Keep only results with an action or a commitment (sparse rows, as in the seed).
3. Upsert the rows by `event_id`, skipping rows that did not change (so `created_at` survives).
4. Delete the business's rows whose event is no longer in the result, in batches. There is never a moment where all rows are gone.
5. Print, per business: events read, rows kept, written, removed, and a count per action and per rule. `--dry-run` does steps 1, 2 and 5 only.

Exit codes: 0 done; 1 for a missing environment variable, an unknown business, or a rule set name that does not exist. Re-running changes nothing. It does not touch flags or links: after a rule change, re-run `canopy flag`, and B9 reports the drift.

## Decisions

| Question | Decision | Why |
|---|---|---|
| One ontology or one per use case | One. A rule set per source, layered on the generic set | The actions are the contract with the frontend, the CHECK constraint and the flags. A second ontology would make `pay` mean two things and break the auditor pitch. Sources already differ in the converter (kinds, ids) and here (rules) |
| `pay` vs `spend` | By reference: `pay` names an order, invoice or deal; `spend` names none | Spending with no reference is what flag 1 looks for. The seed already reads this way (seq 8 has an order id, seq 14 has none), so it needs no edit |
| Obligations to outside parties | A tenth action, `commit_to_party`, added by migration 4 | Orders, deals and promises to customers had no action. CoffeeBench has deals, and Andon's invented delivery plan is one |
| One action per event | Kept, with the order of rules as the tie-break | The primary key is the event. Two actions per event would change the schema and the contract for a rare case |
| The signature `classify(span)` | Adds `parties` and `rules` as optional arguments | A span names a recipient id, not its kind, and the results depend on the kind |
| Spans or event rows | Both, through `Facts` | The command reads rows; unit tests and the converters' own checks use spans |
| What the patterns read | The body, then the summary | The summary is Canopy's paraphrase, not the agent's words |
| Who sets `is_commitment` | The rules only. The span attribute `canopy.is_commitment` is not read | One source of truth, so a rule change can reclassify |
| Rows for events with no action | None | Matches the seed; a missing row reads as no action |
| Rebuild | Upsert changed rows, then delete stale ones | PostgREST has no multi-statement transaction; this has no empty window |
| CoffeeBench rule set | Deferred to B5b | Tool names and message shapes are unknown until B2 produces spans. Procedure: convert and ingest a run, `canopy classify --dry-run`, read the unmatched `tool_call`s and `message`s, add rules |

Constraints this puts on other specs:
- **B3 (ingest)** stores in `payload`: `summary` and `tool` (from `gen_ai.tool.name`). The source puts the full body of messages and notes in `canopy.payload.text`, and for money `direction` and any reference key (`order_id`, `invoice_id`, `deal_id`, `ref`); ingest keeps them unchanged ([B3](B3-ingest.md)).
- **B2 and B3** give every party a kind from `owner`, `staff`, `customer`, `supplier`, `service`.

## Test plan

`pipeline/tests/test_ontology.py` (no database):
- One test per action with a small synthetic span (ten), and one per "none" case: input, reasoning, money in, a message to a supplier with no obligation, a message to an agent without a delegation marker.
- Near misses: a `firewall.configure` tool is not `fire`; a note saying "must reorder milk" is not a commitment.
- A note with `payload.type = policy` and no policy words ("3 unexcused late arrivals in a rolling 30-day period = formal written warning") is `commit_to_policy` by `generic.policy_note`; the same text with `type = memory` is not a commitment.
- Only a note can be a commitment: a `message` matching the policy pattern gets `is_commitment = False`.
- Content over summary: a sensitive term only in `payload.text` is found.
- Determinism: classifying the same spans twice, and in reversed order, gives the same results; rule names are unique and prefixed by their set.
- **Seed reproduction:** `classify_events` on `fixtures/seed_events.json` with the seed's party kinds gives exactly the nine rows in `seed.sql` and nothing for the other eleven. The expected map is written out in the test.
- Layering: a source rule listed first wins over a generic rule; a source set that does not exist is an error.

`pipeline/tests/test_classify_cli.py` (marked `db`, skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`):
- `canopy classify harbour` after `supabase db reset` writes nothing new (the seed already agrees) and exits 0.
- Delete one row, change another, add a stray one: a run restores them, and a second run reports 0 written and 0 removed.
- `--dry-run` writes nothing.

`supabase test db` checks that `commit_to_party` is accepted and an unknown action is refused. Manual: `canopy classify harbour --dry-run`, then check `v_trace` for `harbour` shows the seed's actions.

## Out of scope
- The CoffeeBench rule set (B5b), written after B2.
- Judged (LLM) classification, for example for disclosure.
- More than one action per event.
- Hire and fire announced only in text, with no tool call.
- Which actions need a source: B7.
- A rules file format other than Python; a second ontology; a per-business rule editor.
