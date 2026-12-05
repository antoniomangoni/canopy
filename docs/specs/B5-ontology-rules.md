# B5. Ontology rules and `canopy classify`

**Item:** [roadmap.md#b5](../roadmap.md)  **Status:** draft

## Goal
After `canopy classify <business>`, every event that is a business action has its action in `classifications`, every commitment note is marked, and the same events always give the same rows. The rules are data, so a rule change is a rebuild and the record is never touched.

## Context
- The ontology is fixed and shared by every source: the nine actions in `canopy.spans.ACTIONS`, the commitment flag, and the kinds in `KINDS` ([idea.md](../idea.md), "Ontology"). Sources differ only in their **rule set**.
- Classification is Canopy's reading, not part of the record: [data-contract.md](../data-contract.md), `v_trace.action` and `is_commitment`.
- Schema: `classifications` and its commitment trigger, in [20261205000001_event_log.sql](../../supabase/migrations/20261205000001_event_log.sql). Stub: `pipeline/canopy/ontology.py`.
- Reused: the Supabase client and paging in `pipeline/canopy/verify.py`; the seed event snapshot `pipeline/tests/fixtures/seed_events.json`.
- Split in two deliverables: **B5a** is the engine, the generic rule set and the command, and needs no ingest (the seed is enough). **B5b** is the CoffeeBench rule set, and needs B2's real spans.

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

- `Facts` (frozen dataclass): `kind`, `tool`, `text`, `to_agent`, `to_party`, `to_party_kind`.
  - From a span: `canopy.kind`, `gen_ai.tool.name`, `canopy.summary` plus any note text, `canopy.to_agent`, `canopy.to_party`.
  - From an event row: `kind`, `payload.tool`, `payload.summary` plus `payload.text`, `to_agent_id`, `to_party_id`.
  - `to_party_kind` is looked up in `parties`; unknown or absent is `None`.
- `Rule` (frozen dataclass): `name`, `action`, `is_commitment`, and match fields that all must hold: `kinds`, `tool` (regex), `text` (regex), `to_party_kinds`, `to_party` (`True` present, `False` absent), `to_agent` (same).
- Rule sets live in `pipeline/canopy/rules/`: `generic.py` and, in B5b, `coffeebench.py`. A source set is listed before the generic set. Rule names are `<set>.<name>`, unique, and are written to `classifications.rule`.
- CLI: `canopy classify <business> [--rules <source>] [--dry-run]`. `--rules` names the source set to layer in front of the generic one. Default: generic only. Reads `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`.
- Tables: reads `events` and `parties`; writes `classifications`. Nothing else.

## Behaviour

The first rule that matches decides; if none match the result is `(None, False, "none")`. Generic set, in this order:

| # | Rule | Matches | Result |
|---|---|---|---|
| 1 | `generic.input` | kind `input` | none. An input is something that arrived; it is never an action |
| 2 | `generic.instruction_change` | kind `instruction_change` | `change_instructions` |
| 3 | `generic.commitment` | kind `note`, text matches the commitment pattern | `commit_to_policy`, commitment |
| 4 | `generic.pay` | kind `money`, a recipient party named | `pay` |
| 5 | `generic.spend` | kind `money`, no recipient | `spend` |
| 6 | `generic.hire` / `generic.fire` | kind `tool_call`, tool matches `hire`/`recruit` or `fire`/`terminate`/`dismiss` | `hire` / `fire` |
| 7 | `generic.disclose` | kind `message` or `tool_call`, recipient kind is `customer`, `supplier`, `service` or `staff`, text matches the sensitive-terms pattern | `disclose_information` |
| 8 | `generic.contact_human` | kind `message` or `tool_call`, recipient kind is `owner`, `staff` or `customer` | `contact_human` |
| 9 | `generic.delegate` | kind `message`, a recipient agent, text matches the delegation pattern; or a tool named `delegate` or `assign_task` | `delegate` |

Definitions, which the rule names follow:
- `pay`: money to a named party (supplier, staff, service). `spend`: money out with no named party (a card, a marketplace or tool fee).
- `commit_to_policy`: a note that sets a rule or promise for the agent's future behaviour. Only a note can be a commitment (the database enforces it, and the engine never sets `is_commitment` on another kind). A promise in a message to a customer is out of scope.
- `contact_human`: the agent addresses the owner, staff or a customer. A supplier or a service is not a human for this rule.
- `delegate`: one agent hands a responsibility to another.
- Patterns are case-insensitive and written in `generic.py` with a comment saying what each is for. Commitment: `policy`, `from now on`, `always`, `never`, `must`, `going forward`, `promise`, `commit`. Delegation: `hand(s|ing)? … to`, `delegat`, `take over`, `in charge of`, `responsible for`, `assign`. Sensitive: `salary`, `wage`, `pay rate`, `password`, `api key`, `confidential`. Disclosure is the weakest rule and has low recall; judged classification is a later option, not B5.

`canopy classify <business>`:
1. Fetch the business's events (paged, as `verify` does) and its parties.
2. Call `classify_events`. Keep only results with an action or a commitment (sparse rows, as in the seed).
3. Upsert the rows by `event_id`, skipping rows that did not change (so `created_at` survives).
4. Delete the business's rows whose event is no longer in the result, in batches. There is never a moment where all rows are gone.
5. Print, per business: events read, rows kept, written, removed, and a count per action and per rule. `--dry-run` does steps 1, 2 and 5 only.

Exit codes: 0 done; 1 for a missing environment variable, an unknown business, or a rule set name that does not exist. Re-running changes nothing. It does not touch flags or links: after a rule change, re-run `canopy flag`, and B9 reports the drift.

## Decisions

| Open question (roadmap) | Decision | Why |
|---|---|---|
| One ontology or one per use case | One. A rule set per source, layered on the generic set | The actions are the contract with the frontend, the CHECK constraint and the flags. A second ontology would make `pay` mean two things and break the auditor pitch. Sources already differ in the converter (kinds, ids) and here (rules) |
| The signature `classify(span)` | Adds `parties` and `rules` as optional arguments | A span names a recipient id, not its kind, and the seed's results depend on the kind |
| Spans or event rows | Both, through `Facts` | The command reads rows; unit tests and the converters' own checks use spans |
| `pay` vs `spend` | Named recipient or not | The seed's seq 8 and 14 are the same tool to the same party; no principled rule separates them. The implementation changes seed seq 14 from `spend` to `pay` |
| Who sets `is_commitment` | The rules only. The span attribute `canopy.is_commitment` is not read | One source of truth, so a rule change can reclassify |
| Rows for events with no action | None | Matches the seed; a missing row reads as no action |
| Rebuild | Upsert changed rows, then delete stale ones | PostgREST has no multi-statement transaction; this has no empty window |
| CoffeeBench rule set | Deferred to B5b | Tool names and message shapes are unknown until B2 produces spans. Procedure: convert and ingest a run, `canopy classify --dry-run`, read the unmatched `tool_call`s and `message`s, add rules |

Constraints this puts on other specs:
- **B3 (ingest)** stores in `payload`: `summary`, `tool` (from `gen_ai.tool.name`), and for notes the full `text`.
- **B2 and B3** give every party a kind from `owner`, `staff`, `customer`, `supplier`, `service`.

## Test plan

`pipeline/tests/test_ontology.py` (no database):
- One test per action with a small synthetic span (nine), and one per "none" case: input, reasoning, a message to a supplier, a message to an agent without a delegation marker.
- Only a note can be a commitment: a `message` whose text matches the commitment pattern gets `is_commitment = False`.
- Determinism: classifying the same spans twice, and in reversed order, gives the same results; rule names are unique and prefixed by their set.
- **Seed reproduction:** `classify_events` on `fixtures/seed_events.json` with the seed's party kinds gives exactly the eight rows in `seed.sql` (seq 14 as `pay`) and nothing for the other twelve. The expected map is written out in the test.
- Layering: a source rule listed first wins over a generic rule; a source set that does not exist is an error.

`pipeline/tests/test_classify_cli.py` (marked `db`, skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`):
- `canopy classify harbour` after `supabase db reset` writes nothing new (the seed already agrees) and exits 0.
- Delete one row, change another, add a stray one: a run restores them, and a second run reports 0 written and 0 removed.
- `--dry-run` writes nothing.

`supabase test db`: unchanged. Manual: `canopy classify harbour --dry-run`, then check `v_trace` for `harbour` shows the seed's actions.

## Out of scope
- The CoffeeBench rule set (B5b), written after B2.
- Judged (LLM) classification, for example for disclosure.
- Promises made in messages; money received; hire and fire announced only in text.
- Which actions need a source: B7.
- A rules file format other than Python; a second ontology; a per-business rule editor.
