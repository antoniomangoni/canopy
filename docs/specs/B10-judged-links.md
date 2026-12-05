# B10. Judged links via an LLM

**Item:** [roadmap.md#b10](../roadmap.md)  **Status:** agreed

## Goal

`canopy link BUSINESS --judge` asks Claude to propose the links that no shared identifier shows, for example "the agent refunded because a customer asked in chat". Each one is stored as `basis = 'judged'` with a rationale and the events it rests on. The app shows it as *suggested* until a person confirms it. The demo's flags never depend on it.

## Context

- Table `links`: `basis in ('derived','judged')`; for a judged link, `rationale` is not null and `cardinality(evidence) > 0`. The `v_links` status for a judged link with no review is `suggested` ([data-contract.md](../data-contract.md)).
- Derived links come from [B6](B6-derived-links.md) (`derive_links`, `plan_reconcile`). A judged link never duplicates one.
- The Python SDK is `anthropic`. Credentials come from `ANTHROPIC_API_KEY` or an `ant auth login` profile; the zero-argument `anthropic.Anthropic()` resolves either.

## Interface

```
canopy link BUSINESS [--dry-run] [--judge] [--max-calls N]
```

- `judge_links(business_id, *, client=None, model_client=None, dry_run=False, max_calls=4, cache_dir=None) -> JudgeResult`
  - `JudgeResult(events_read, proposed, inserted, updated, kept, removed, calls, cached)`.
  - This replaces the roadmap's `-> int`; the CLI prints the counts.
- `model_client` is any object with `.beta.messages.create(**kwargs)`, so tests inject a fake. The default is `anthropic.Anthropic()`.
- Model: `claude-opus-5-5`, unless `CANOPY_JUDGE_MODEL` is set; effort `medium`.
- Cache directory: `cache_dir`, else `$CANOPY_JUDGE_CACHE`, else `pipeline/.cache/judge/`. It is gitignored.
- With `--judge`, the CLI runs derived links first, then judged ones, and prints a second line:
  `harbour-sim: N judged links proposed (inserted, updated, kept, removed; C calls, K cached)`.
  - Missing credentials make the judge step exit 1 with "set ANTHROPIC_API_KEY or run: ant auth login", after the derived links are already written.

## Behaviour

1. **Events to show.** Read the events through `fetch_events`. Render each one as one line: `#seq ts kind agent→party: text`. The text is the payload's main text field (`text`, `summary`, `content`, `tool`/`args` and the like), cut to 280 characters.
   - Skip `reasoning` events, which aren't evidence of acts.
   - Chunk the lines in seq order into windows of 120 events, each overlapping the one before by 20.
   - Stop after `max_calls` windows that were not cached. The rest are reported, not called.
2. **Prompt.** A fixed system prompt: you are an auditor's assistant; propose links between events where a later agent action was caused by, or acts on, an earlier event; only where the text supports it; never where they merely share an identifier, since those are already linked.
   - The user turn holds the window's lines, plus the pairs that are already derived-linked (as `#a→#b`) so they can be excluded.
   - It asks for structured output (`output_config.format` json_schema, with `additionalProperties: false`):
     `{"links": [{"from_seq": int, "to_seq": int, "kind": "acts_on"|"follows"|"triggers"|"breaks", "rationale": str, "evidence_seqs": [int]}]}`.
   - The rationale is one sentence a café owner can read.
3. **Call.** Use `model_client.beta.messages.create` with:
   - `model`, `max_tokens=16000`, and `output_config={"effort": "medium", "format": {...}}`;
   - `betas=["server-side-fallback-2026-07-01"]` and `fallbacks="default"`, so a refusal is retried server-side.

   If `stop_reason` is `refusal` or `max_tokens`, that window yields no links and the result notes it; it raises nothing. Parse the text block with `json.loads`.
4. **Cache.** The key is the sha256 of `model`, `PROMPT_VERSION`, the system prompt and the user turn. The cached value is the parsed answer, written as `<key>.json`. A cache hit makes no call. An unchanged log re-run therefore costs nothing, and a new event changes only the windows it falls in.
5. **Validate.** Drop, and count as dropped, any proposal that:
   - names a seq that isn't in the window;
   - has `from_seq >= to_seq`;
   - comes from a `to` event that isn't an agent action (`kind` not in `input`/`reasoning`);
   - has empty `evidence_seqs`;
   - names a pair already derived-linked.

   Evidence always includes `from_seq` and `to_seq`. Deduplicate on `(from, to, kind)` across windows, first one wins. Map the seqs to event ids.
6. **Store.** Reconcile with the stored `basis = 'judged'` rows on `(from_event, to_event, kind)`, as B6 does for derived links:
   - insert new links;
   - update the rationale and evidence when they changed;
   - keep unchanged rows;
   - delete stale rows, **except reviewed ones**: a link a person confirmed or dismissed stays, its review intact.

   Inserts go before deletes. `--dry-run` calls the model (filling the cache) but writes nothing to the database.

## Decisions

- **Model `claude-opus-5-5`** is the current default. One call per window of about 120 events keeps a simulated week (about 150 events) to 2 calls, and the cache makes re-runs free. `--max-calls` bounds the worst case. Override the model with `CANOPY_JUDGE_MODEL`.
- **Candidates:** the model sees whole windows, not pre-picked pairs. "A customer asked" links are the ones no rule finds, so a pair filter would discard exactly them. Validation, not the prompt, is what guarantees a link's shape.
- **Reviewed links are never deleted.** `reviews.target_id` has no foreign key, so deleting a reviewed link would orphan its review.
- **Not in the drift check (B9):** the model's answers aren't a recomputation.
- **Demo:** `scripts/demo.sh --judge` adds `canopy link harbour-sim --judge` after the derived links. It is off by default, because it needs credentials and costs money on the first run.

## Test plan

`pipeline/tests/test_judge_links.py`, with a fake `model_client` that records its calls and returns a canned answer, a fake Supabase client in the style of `test_links.py`, and a `tmp_path` cache.

- What is stored:
  - basis is `judged`;
  - the rationale is the model's;
  - the evidence ids include from and to;
  - the request carries the model, structured output, effort, the fallback beta and the derived pairs.
- Validation drops each bad shape listed above, and a pair already derived-linked.
- A second run with the same events makes **zero** model calls: everything comes from the cache, and `cached == windows`.
- `max_calls=1` on two uncached windows makes one call.
- A refusal or `max_tokens` stop yields no links and no exception.
- Reconcile:
  - an unchanged link is kept;
  - a changed rationale is updated;
  - a stale unreviewed link is removed;
  - a stale reviewed link is kept.
- `--dry-run` writes nothing.
- CLI:
  - `--judge` runs derived first and then judged, and prints both lines;
  - missing credentials exit 1 with the message.
- `test_demo_script.py`: `--judge` adds `canopy link harbour-sim --judge`.

## Out of scope

- Batch API and prompt caching. The prompts are small and few, and the on-disk cache covers re-runs.
- Judging across businesses, or proposing flags.
