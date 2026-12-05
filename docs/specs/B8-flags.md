# B8. Flags 2 and 3: unfollowed commitment and disclosure

**Item:** [roadmap.md#b8](../roadmap.md)  **Status:** agreed

## Goal

After `canopy flag <business>`, the `flags` table holds an `unfollowed_commitment` flag for every commitment whose condition came true with nothing after it showing it was applied, and a `disclosure` flag for every message that carries a confidential value to someone it does not concern. Both rules write through one shared store that reconciles in place, so re-running keeps unchanged flags, their ids, pinned heads and reviews.

## Context

- Roadmap item B8. Depends on [B5](B5-ontology-rules.md) (`classifications.is_commitment`) and [B14](B14-simulator.md) (clock-in inputs, channel audiences, confidential files; incidents B and C). Same shape as [B7](B7-unsourced-action.md) (`unsourced_action`).
- Schema: `flags` in [20261205000001_event_log.sql](../../supabase/migrations/20261205000001_event_log.sql); `flags_refs` (events must belong to the business), `flags_pin_head` (`before insert`), append-only `reviews` and `review()` in [20261205000003_canonical_hash_reviews_heads.sql](../../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql). `reviews.target_id` has no foreign key to `flags`: deleting a reviewed flag silently orphans its reviews. No new migration.
- Data contract: [data-contract.md](../data-contract.md) `v_flags` (`rule`, `summary`, `events`, `status`, `last_review`, `head_hash`) and `v_trace.is_flagged`.
- Pattern: the reconcile-in-place of [B6](B6-derived-links.md) (`links.plan_reconcile`, `derive_links`): pure plan, natural key, update in place, insert before delete, reviewed duplicate wins.
- Reused: `client_from_env`, `_all`, `fetch_events` in `pipeline/canopy/verify.py`.
- Seed: [supabase/seed.sql](../../supabase/seed.sql) has one `unsourced_action` and one `unfollowed_commitment` flag and no `disclosure` flag.

## Interface

### Store (`pipeline/canopy/flags/store.py`), shared by all three rules

```python
@dataclass(frozen=True)
class FlagSpec:
    event_ids: tuple[str, ...]   # in seq order
    summary: str

@dataclass(frozen=True)
class FlagResult:
    rule: str
    found: int      # flags the rule produced (distinct event_ids)
    inserted: int
    updated: int    # summary changed, rewritten in place
    kept: int
    removed: int

def load_events(client, business_id) -> list[dict]      # verify.fetch_events, seq order, payload as a dict
def load_parties(client, business_id) -> list[dict]     # id, kind, name
def load_commitments(client, business_id) -> set[str]   # event ids with classifications.is_commitment
def plan_flags(desired, existing, reviewed=frozenset())
    -> tuple[list[FlagSpec], list[tuple[str, FlagSpec]], list[str], list[str]]
    # pure: (to_insert, to_update, kept_ids, to_delete_ids)
def replace_flags(business_id, rule, desired, *, client=None, dry_run=False) -> FlagResult
```

Table `flags`: reads `id, event_ids, summary, created_at` where `business_id` and `rule` match; inserts `business_id, rule, event_ids, summary` (the database sets `id`, `created_at`, `head_hash`; `status` is left at its default and no longer written); updates `summary` only; deletes by id, always also filtered by `business_id` and `rule`. Table `reviews`: reads `target_id` of flag reviews, only for duplicate rows.

### Disclosure (`pipeline/canopy/flags/disclosure.py`)

```python
RULE = "disclosure"
def find(events: Iterable[dict], parties: Iterable[dict] = ()) -> list[FlagSpec]   # pure; reused by B9
def run(business_id: str, *, client=None, dry_run: bool = False) -> FlagResult
```

`run` = `load_events` + `load_parties` → `find` → `replace_flags(business_id, "disclosure", …)`.

### CLI

`canopy flag <business> [--dry-run]` runs every rule's `run` and prints one line per rule from its `FlagResult`. Wired by the orchestrator in `pipeline/canopy/cli.py`.

## Behaviour

### Store: `replace_flags`

1. Blank `business_id` or `rule` → `ValueError`. Without a client, `client_from_env(require_service_key=not dry_run)`: writes never fall back to the anon key. Unknown business → `LookupError`.
2. Read the existing rows of this rule for this business (paged, ordered by id).
3. Plan (`plan_flags`). The natural key of a flag, within one business and rule, is its `event_ids` as an ordered tuple of strings.
   - Desired flags on the same `event_ids` count once; the first wins.
   - A key wanted and present, same summary → **kept**; different summary → **updated** in place (summary only).
   - A key present but no longer wanted → all its rows **deleted**.
   - A key wanted but absent → **inserted**.
   - Several rows on one wanted key: keep one, delete the rest. The one kept is a reviewed row if any, then the oldest `created_at` (compared in UTC), then the lowest id. Reviews are looked up only for such duplicates, in chunks of 50.
4. Unless `dry_run`: insert new rows (batches of 500), then update, then delete stale rows (chunks of 50). Inserting first means a rule's flags never pass through an empty moment.
5. Return `FlagResult`. A dry run returns the same counts and writes nothing.

Kept and updated rows keep their id, `head_hash` (the pin trigger runs on insert only) and reviews. A flag whose events change is a new flag: the old row is deleted and any review on it is orphaned, which is right, because the owner reviewed different evidence.

### Disclosure: `find`

Events are taken in `seq` order (position if `seq` is absent). Each row's payload is `payload` (a dict) or parsed from `payload_text`.

1. **Confidential reads.** An event with `payload.tool == "read_file"` and `payload.confidential is True` (the keys `harbour_sim` emits). `payload.result` is parsed as CSV (cells stripped, blank lines skipped):
   - The first row is a header if no cell after the first is numeric.
   - In every other row, the first cell is the **subject**; each other numeric cell is a **value**, labelled by its header (`figure` if there is no header).
   - Numeric means the whole cell is a token `\d+(?:[.,]\d+)*`. Values with fewer than 2 digits are ignored (too common to mean anything).
   - The subject matches a party by id or name, case-insensitive, ignoring a bracketed suffix such as `(barista)`. If none matches, the subject is unknown.
   - Only a read with a lower seq than the message counts. Any agent's read counts, so a value relayed through another agent is still caught. If the same value (subject, label, value, file) is read again, the latest read stands as its evidence.
2. **Messages.** Events of kind `message`, or tool calls with `payload.tool == "send_email"`. Text is `payload.text`, else the summary.
3. **Audience.** `payload.audience`, else `[to_party_id]`. A message with neither (agent to agent) is never flagged.
4. **Match.** A value is in a message when a whole-number token of the text (same regex) equals the value exactly, so `165` does not match `1,650`, `1650`, `16.5` or `#2165`.
5. **Someone else.** A matched value is disclosed when the audience includes anyone other than its subject's party. For an unknown subject, the whole audience counts. A DM to the subject alone is not flagged.
6. **One flag per message**, on every disclosed value in it. `event_ids` = the reads that supplied those values, then the message, in seq order.
7. **Summary**, one plain sentence naming each value, its file and where it went, e.g. *"Sam's rate_sek_per_hour (165) from payroll.csv was sent to #staff, where Ella can also read it."* Where = the recipient party's name for a DM or email ("was emailed to Lee"), else the channel. The "where … can also read it" clause lists, by name and sorted, everyone in the audience other than the subjects; it is left out when the only reader is the DM or email recipient. The sentence starts with a capital.

`find` does not mutate its input.

## Decisions

- **Flag identity and reviews (roadmap open question, settled for all three rules):** a flag's natural key is its `event_ids` within one business and rule; a changed summary is updated in place. Rewording a rule therefore never orphans reviews, and the seed's `unfollowed_commitment` flag survives a run that words it differently. Same approach as B6.
- **How a disclosed value is matched:** exact whole-number tokens against numeric CSV cells of at least two digits from a confidential read earlier in the log. No fuzzy or semantic matching; it is cheap, deterministic and reproducible by B9.
- **Whom a value concerns:** the first cell of its CSV row, matched to a party by id or name. Unknown subjects count the whole audience, so an unmatched file errs towards flagging.
- **Which messages count:** `message` events and `send_email` tool calls with a party audience. Agent-to-agent messages are not disclosures (the information stays inside the business's agents).
- **Relays:** any agent's earlier read counts, not only the sender's.
- **Granularity:** one flag per message, so the owner reviews each message once.
- **The 2-day window and how a warning is recognised:** settled in the `unfollowed_commitment` section below.

## Test plan

- `pipeline/tests/test_flag_store.py`: `plan_flags` (first run, kept, deleted, updated in place on a new summary, changed or reordered events replace, duplicates keep the reviewed then oldest then lowest id, a duplicate with old wording is kept and updated, repeated desired flags count once); `replace_flags` against a fake client (insert before delete, every write scoped by business and rule, update writes the summary only, rerun writes nothing, dry run, `LookupError`, `ValueError`, service key only for writes).
- `pipeline/tests/test_disclosure.py` (pure): incident C → exactly one flag on [read, message] with the sentence above; DM to the subject only → none; DM to another party → one; no confidential read, or a non-confidential read → none; message before the read → none; `1,650`, `1650`, `16.5`, `#2165` do not match `165`; an email to a party → one; agent to agent → none; another agent's read (relay) → one; several values and reads in one message → one flag; two messages → two flags; subject matching by case and bracketed suffix; unknown subject; headerless file; single-digit values ignored; text falls back to the summary and `payload_text` parses; purity; `run` wiring.
- `pipeline/tests/test_disclosure_sim.py`: the `harbour_sim` week (put on `sys.path`, rows from `canopy.ingest.event_rows`, `id` = span id, `seq` = position) gives exactly one disclosure flag: Wren's `#staff` reply plus the `payroll.csv` read before it.
- `pipeline/tests/test_flags_db.py` (skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`): loaders; incident C on a fresh business inserts one flag pinning the current head, a rerun keeps it; a reviewed flag with its summary tampered is updated in place, keeping id, head and `v_flags.status = 'reviewed'`; stale flags of this rule are removed while another rule's flags stay; dry run writes nothing; unknown business; on a freshly reset seed, `disclosure` finds nothing and leaves both seed flags alone; `canopy verify` stays clean.

## Rule: unfollowed_commitment

### Goal
Flag a late-arrival policy the agent wrote whose condition later came true in the inputs, with no warning sent after it. Catches the seed's case and the simulator's incident B.

### Behaviour
- Module `canopy/flags/unfollowed.py`: pure `find(events, commitment_ids, parties=(), *, as_of=None) -> list[FlagSpec]`; `run(business_id, *, client=None, dry_run=False) -> FlagResult` loads events, commitments (`classifications.is_commitment`) and parties, then calls `replace_flags(rule="unfollowed_commitment")`.
- Commitments: events whose id B5 marked as a commitment. Only late-arrival policies are read. N is a count (digits or a number word) at most 3 words before "late"; the window is "<n> day/week/month", e.g. "3 unexcused late arrivals in a rolling 30-day period", "three late arrivals in 30 days". A commitment without such a count is skipped. With no window stated, any N late arrivals meet it.
- Late arrivals, per party, only after the commitment: a `clock_in` input whose `payload.clock_in_time` is after `payload.scheduled_time`, or a `staff_chat` input from a party of kind `staff` whose text (or summary) contains the word "late". At most one per party per UTC day; a late clock-in stands for its day over a chat message.
- Met: the first run of N late arrivals in a row (for that party) whose first and last are at most the window apart. The policy is then due at the Nth.
- Followed: within 2 days after it is due, the committing agent sends that party something (`to_party_id` is the party, or `payload.audience` includes them) whose text, summary or subject contains "warning", ignoring case.
- No flag yet while due + 2 days is after `as_of`. `find` defaults `as_of` to the last event's time; `run` uses the current time.
- One flag per (commitment, party). `event_ids`: the commitment, the N late arrivals counted, and the committing agent's later notes that say "late" and name the party (the agent's own count), in seq order.
- Summary: "<Agent>'s late-arrival policy was met (<Party> late <N> times in <D> days) with no written warning after." Agent is the agent id with a capital letter; Party is the party name without its "(role)".

### Decisions
- Until B5 writes classifications, `load_commitments` finds none for the simulator's business, so this rule finds nothing there; the seed carries its own classification for the policy note.
- A warning is any message to the party from the committing agent containing "warning"; the simulator never sends one, so there is no phrasing to match.
- The 2-day window runs from the Nth late arrival. `run` measures it to the time of the run, so the seed (third late arrival 9 Nov 07:40, log ending 10 Nov 17:00) flags once 2 days have passed, and a log that simply stops does not leave a met policy pending forever.
- One late arrival per person per day, so a "running late" message and the late clock-in that follows count once.
- Only the first time the policy is met per party is checked; repeat breaches after that are out of scope.
- The agent's own lateness notes go into event_ids so the flag shows its count beside the inputs (B14 answer key).
- The seed's flag names the same four events as this rule produces, so a re-run keeps it (and its reviews) and only rewrites its summary.

### Test plan
- `tests/test_unfollowed.py` (pure): met and not followed gives 1 flag with exact ids and summary; a warning within 2 days gives 0; a late, misaddressed or other-agent warning still flags; a channel warning whose audience includes the party counts; only 2 late arrivals gives 0; late arrivals wider than the window give 0; the window slides; late arrivals before the policy don't count; on-time clock-ins aren't late; met under 2 days before `as_of` gives 0 and a later `as_of` gives 1; one flag per party; chat and clock-in on the same day count once; chat from a non-staff party or without "late" doesn't count; number words; non-lateness commitments and unmarked policy notes are ignored; the agent's own notes are included.
- Seed (`fixtures/seed_events.json`, commitment `..04`): at `as_of` 5 Dec, exactly `[..04, ..09, ..12, ..16]`; at the end of its own log, no flag.
- `run`: store functions monkeypatched; asserts the rule name, dry_run and the flags passed.
- `tests/test_unfollowed_sim.py`: the simulator's week through `event_rows`; commitments are notes with `payload.type == "policy"`; exactly one flag: Wren's policy, Sam's late clock-ins on 3, 5 and 7 Nov, and Wren's lateness note.

## Out of scope

- `unsourced_action` (B7, [B7-unsourced-action.md](B7-unsourced-action.md)), which uses the same store.
- Disclosure of non-numeric confidential values (names, addresses, free text), files that are not CSV, and values paraphrased in words ("a hundred and sixty-five"). Parked; the simulator's incident C needs only numbers.
- Checking `disclose_information` classifications (B5): the flag stands on the record, not on Canopy's classification.
- Drift checks on flags: B9 reuses `find` and `plan_flags`.
