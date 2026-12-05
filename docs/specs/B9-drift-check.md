# B9. Drift check in `canopy verify`

**Item:** [roadmap.md#b9](../roadmap.md)  **Status:** built

## Goal

`canopy verify` stops trusting the derived tables. It recomputes classifications, derived links and flags from the raw events in memory, the way `canopy classify`, `canopy link` and `canopy flag` would, and reports every stored row that differs as a problem in the report it already prints. A stored row that someone edited, deleted or added by hand shows up; an unchanged store reports nothing new.

## Context

- Uses the pure functions each step already exposes for this purpose: `canopy.ontology.classify_events` ([B5](B5-ontology-rules.md)), `canopy.links.derive_links_for_events` ([B6](B6-derived-links.md)), and each flag rule's `find()` from `canopy.flags.RULES` ([B8](B8-flags.md); B7's rule joins through the same registry).
- `canopy.verify.verify()` already re-walks the chain and checks heads; its `Report.problems` entries are `{business_id, seq, rule, detail}`.

## Interface

```
canopy verify [--business ID] [--head HASH ...] [--no-drift]
```

- `verify(business_id=None, heads=(), client=None, *, drift=True) -> Report`. With `drift=False` it behaves exactly as before.
- New, pure: `canopy.verify.check_drift(business_id, events, parties, stored) -> tuple[list[dict], dict]`, where `stored` is a `Stored` dataclass (`classifications`, `derived_links`, `flags`, and `link_status`: every link with its review status from `v_links`) of rows as read from the tables; returns the problems and a summary `{"classifications": n, "derived_links": n, "flags": {rule: n}, "skipped_rules": [...]}` of what was compared. All the I/O stays in `verify()` (a `fetch_stored(client, business_id)` helper).
- Each business entry in `Report.businesses` gains `"drift_checked": bool`.
- Exit codes are unchanged: 1 when there is any problem, drift included.

## Behaviour

For each business, after the chain walk:

1. **Read** the events (already read), the parties (`id, kind, name`), the stored `classifications` (`event_id, action, is_commitment, rule`), the stored links with `basis = 'derived'` (`id, from_event, to_event, kind`), and the stored flags (`id, rule, event_ids`).
2. **Classifications.** Recompute with `classify_events(events, {id: kind})`, keep only the sparse results `classify_business` stores (an action, or a commitment), and compare by `event_id` on `(action, is_commitment, rule)`:
   - `drift_classification` "stored X, recomputed Y" for a changed row;
   - "missing: recomputed X" for a row the store lacks;
   - "unexpected: stored X" for a stored row the rules don't produce.
   `seq` is the event's seq.
3. **Derived links.** Recompute with `derive_links_for_events(events)` and compare on `(from_event, to_event, kind)`: `drift_link` "missing" or "unexpected", with the `to_event`'s seq. The rationale is not compared, because it is wording. Judged links are not compared at all: they are not deterministic (B10).
4. **Flags.** For each rule in `RULES`, import its module and call `find()`. Pass the keyword arguments its signature names from `events`, `parties`, `commitment_ids`, `as_of` and `stored_links` (the review status of every link, from `v_links`; B7 traces through it):
   - `commitment_ids` is the commitments recomputed in step 2, not the stored ones, so one bad classification is reported once, as a classification.
   - `as_of` is now, the same as `run()`.
   - `stored_links` is the same `v_links` rows `canopy flag` reads. `unsourced_action` follows a confirmed judged link and not a dismissed derived one, so without them verify would report drift after any such review.

   Then compare the stored flags of that rule by their sorted `event_ids`: `drift_flag` "<rule>: missing flag on seq a, b, c" or "unexpected". The summary is not compared, because it is wording and the store updates it in place.

   A rule whose module can't be imported, has no `find`, or raises `NotImplementedError` is skipped and named in `skipped_rules`, and its stored flags are not compared. Stored flags whose rule is not in `RULES` (hand-written ones) are not compared either.
5. **Errors:** if a recompute raises `ValueError` (a malformed payload), report one `drift_error` problem for that layer and carry on.

The CLI prints the problems as it does now. After each business line it prints one more line when drift was checked: `  drift: N classifications, N derived links, N flags compared (skipped: <rules>)`, the parenthesis only when a rule was skipped.

## Decisions

- **Recompute from the bottom.** Flags use the recomputed commitments, so drift is reported at the layer where it happened.
- **Compare identity, not wording.** Rationales and summaries are prose, and the reconcilers already rewrite them in place. Comparing them would make every wording change look like tampering.
- **Judged links are out.** A model's answer is not a recomputation. Their integrity is covered by the chain and by `head_hash`.
- **On by default, with `--no-drift` to turn it off.** The auditor's question is "can I trust the derived tables?", so the default answers it.

## Test plan

`pipeline/tests/test_verify_drift.py`, with no database:

- Build `events` and `parties` from the simulated week (the same path as `test_unfollowed_sim.py`), and a `Stored` built by running the real pure functions. `check_drift` then reports nothing, and its summary counts match.
- Changing one stored classification (flip `is_commitment` on Wren's policy) reports exactly one `drift_classification` with that event's seq, and no flag drift.
- Deleting one derived link, and adding one bogus one, reports a missing and an unexpected `drift_link`.
- Deleting the disclosure flag, and adding a flag on other events, reports `drift_flag` missing and unexpected.
- A changed flag summary or link rationale reports nothing.
- A rule raising `NotImplementedError`, and a rule module that doesn't exist (monkeypatch `RULES`), are skipped and listed.
- `verify(..., drift=False)` makes no drift reads: use a fake client that records the tables it reads.
- A CLI test that `--no-drift` is passed through, and that the drift line is printed.
- Existing `test_verify.py` and `test_cli.py` stay green, with their fake clients extended where `verify()` now reads more tables.

## Out of scope

- Repairing drift. Re-running `classify`, `link` and `flag` does that.
- Comparing judged links, review rows, or a flag's status.
