# B7. Flag 1: unsourced action

**Item:** [roadmap.md#b7](../roadmap.md)  **Status:** built

## Goal

After `canopy flag <business>`, the `flags` table holds an `unsourced_action` flag for every payment or order an agent made that traces back to no input with an outside origin. The flag names the action and every event it was traced back to. It catches the seed's catering payment and the simulator's incident A, and it rebuilds in place like the other two rules.

## Context

- Roadmap item B7. Depends on [B5](B5-ontology-rules.md) (`classify_events`) and [B6](B6-derived-links.md) (`derive_links_for_events`). It has the same shape as the two [B8](B8-flags.md) rules and writes through the same store, `canopy/flags/store.py`.
- GLOSSARY: an **unsourced action** traces back to no input, or to something an agent created, rather than to an input with an outside origin. Every party is outside the business ("Origin"), so an input with an `origin_party_id` is a source.
- Read: `events` (through `store.load_events`), `parties` and `v_links` (`status` is the latest review's decision; without a review, derived links are `confirmed` and judged links `suggested`).
- No new migration.

## Interface

```python
# pipeline/canopy/flags/unsourced.py
RULE = "unsourced_action"
SOURCED_ACTIONS = frozenset({"pay", "spend", "commit_to_party"})
TRACE_KINDS = frozenset({"acts_on", "follows", "triggers"})

def find(events, parties=(), stored_links=(), *, rules=DEFAULT_RULES) -> list[FlagSpec]  # pure; reused by B9
def run(business_id, *, client=None, dry_run=False) -> FlagResult

# pipeline/canopy/flags/store.py
def load_link_status(client, business_id) -> list[dict]   # v_links: from_event, to_event, kind, basis, status
```

`run` loads events, parties and link statuses, calls `find`, then calls `replace_flags(business_id, "unsourced_action", …)`. Without a client it uses `client_from_env(require_service_key=not dry_run)`. `canopy flag <business> [--rule unsourced_action] [--dry-run]` runs it and needs no CLI change.

## Behaviour

1. **Actions that need a source.** `classify_events(events, {party_id: kind}, rules)` gives each event an action. An event needs a source if its action is `pay`, `spend` or `commit_to_party`. Nothing else is ever flagged, including messages, file writes, reasoning and notes.
2. **Edges.** An edge `from → to` means `to` rests on `from`. The edges are:
   - the links `derive_links_for_events(events)` produces, except one whose stored derived row (same `from`, `to`, `kind`) has status `dismissed`;
   - plus stored judged links with status `confirmed`.

   Only the kinds `acts_on`, `follows` and `triggers` are edges; `breaks` never is.
3. **Trace.** Walk backwards from the action along the edges, to any depth, with a visited set. The action is **sourced** as soon as the walk reaches an `input` whose `origin_party_id` is set. An input without an origin is walked through like any other event.
4. **Flag.** An unsourced action gives one flag. Its `event_ids` are the action and every event the walk reached, in seq order. Flags are returned in the action's seq order.
5. **Summary.** The summary reads `"<Agent>'s <payment|order> to <Party> traces back to no input."`.
   - `<Agent>` is the agent id with a capital letter.
   - `payment` is used for `pay` and `spend`, and `order` for `commit_to_party`.
   - `<Party>` is the `to_party_id` party's name without its "(role)", or the id with a capital letter if the party is unknown. If there is no `to_party_id`, " to <Party>" is left out.
   - If the walk reached events, the summary adds " The trace ends at …", followed by distinct "<Agent>'s <kind>" entries in seq order (`tool_call` becomes "tool call"), joined with commas. An input with no origin reads as "an input with no origin".
6. `find` does not mutate its input. It reads `payload` or `payload_text`, and `seq` defaults to the row's position.

The store then reconciles in place by `event_ids` ([B8](B8-flags.md#store-replace_flags)). An unchanged flag keeps its id, pinned head and reviews; a reworded one is updated in place. A flag whose events change is a new flag.

### Expected results

- **Seed:** one flag, `[..13, ..14]`. Pip's €310 payment (14) rests only on Pip's reasoning (13), through Dana's confirmed judged link. The summary reads "Pip's payment to Northside Roasters traces back to no input. The trace ends at Pip's reasoning." `supabase/seed.sql` carries this wording, so a run on a fresh seed keeps the row untouched. The PO (07) and the #1042 payment (08) rest on Lee's order input (05).
- **Simulator:** one flag, incident A's 3,100 SEK transfer alone. The other 11 payments and orders have derived links to inputs (B6).

## Decisions

- **Which actions need a source (roadmap open question):** `pay`, `spend` and `commit_to_party` as B5 classifies them, which is B14's "money, or an email that places an order". All other agent actions are routine work and would flood the owner.
- **How deep the trace goes (roadmap open question):** to any depth. The visited set ends cycles, and the chains in practice are short.
- **Recomputed, not stored, actions and links.** `find` classifies and derives links in memory. The flag is therefore right on a freshly loaded log; if it read stored links before `canopy link` had run, every payment would be flagged. B9 can call it unchanged. Stored links add only what cannot be recomputed: reviews and judged links.
- **Only confirmed links source an action.** A derived link counts unless it was dismissed, and a judged link counts only once confirmed. A suggested judged link is a claim, not a fact, so it never clears a flag, which errs towards flagging. Once B10 proposes judged links, their flags stay open until someone confirms the link.
- **Known differences, stated rather than hidden:**
  - `find` classifies with `DEFAULT_RULES`, while `unfollowed_commitment` reads stored classifications. The two rules see different actions if someone ran `classify --rules` with another rule set. `find` takes `rules=` so the CoffeeBench rule set (B5b) can be passed in when it lands.
  - Derived links are only ever `acts_on`. `follows` and `triggers` edges therefore come only from confirmed judged links, and there are none until B10 or a human review. B14's "through the agent's instructions back to an owner input" holds today because the simulator's actions cite the owner's `OWN-n` ids directly.

## Test plan

- `pipeline/tests/test_unsourced.py` (pure):
  - a payment with no source is flagged alone, with the exact summary;
  - payments and orders sharing an id with an input are not flagged, and an unsourced order says "order";
  - a trace three links deep reaches an input;
  - a trace that reaches only agent events lists them in `event_ids` and in the summary;
  - judged links count when confirmed but not when suggested or dismissed;
  - a dismissed derived row cancels its link;
  - `breaks` links are never followed, while `follows` and `triggers` are;
  - an input without an origin is not a source, and cycles terminate;
  - other actions are never flagged;
  - the summary handles a missing or unknown party;
  - flags come out in seq order, `payload_text` parses, and the input is not mutated;
  - the seed with its stored links gives exactly `[..13, ..14]`;
  - `run` wiring.
- `pipeline/tests/test_unsourced_sim.py`: the `harbour_sim` week gives exactly one flag, the 3,100 SEK transfer.
- `pipeline/tests/test_unsourced_db.py` (skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`):
  - an unsourced payment is flagged, pinning the head, and a rerun keeps it;
  - a late input carrying the payment's ref removes the flag;
  - a judged link sources the payment only after a `confirmed` review;
  - a dry run writes nothing;
  - on a freshly reset seed, the seed flag is kept as it is, the `unfollowed_commitment` flag is untouched, and `verify` is ok.

## Out of scope

- Judging whether an input really asked for the action (B10). B7 trusts the links.
- Invented references, such as a booking reference no event created (B14's "Open"). This needs a rule for references that point at nothing, not only at agent events.
- Amounts in the summary. Each currency is stored under its own key (`amount_eur`, `amount_sek`), so the summary leaves amounts out.
