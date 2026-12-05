# Canopy: data contract for the frontend

**Dated:** 5 Dec 2026
**Companion to:** [roadmap.md](roadmap.md)
**Terms:** as defined in [GLOSSARY.md](../GLOSSARY.md)

The frontend (`app/`, Vite + React + TypeScript) reads the Supabase views below. It reads with the anon key, which can select but never write to a table. Its one write is the `review()` function (below), which adds an owner's decision on a flag or link beside the record. The Python pipeline in this repo writes everything else.

The views are defined in [`supabase/migrations/20261205000002_read_views.sql`](../supabase/migrations/20261205000002_read_views.sql); `v_flags`, `v_links` and `v_chain_status` gained columns, and `review()` was added, in [`20261205000003_canonical_hash_reviews_heads.sql`](../supabase/migrations/20261205000003_canonical_hash_reviews_heads.sql); the action `commit_to_party` was added in [`20261205000004_commit_to_party.sql`](../supabase/migrations/20261205000004_commit_to_party.sql). Any change to a column here needs a new migration and an update to this page (and `app/src/data/types.ts`) in the same commit.

Until real data is loaded, the seed ([`supabase/seed.sql`](../supabase/seed.sql)) fills every view with data. It describes one fictional café, Harbour Café, which has three agents, five outside parties, 20 events, two open flags, and one judged link the owner has confirmed.

## Connecting from `app/`

- Copy [`app/.env.example`](../app/.env.example) to `app/.env.local` and set `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` (optional: `VITE_BUSINESS_ID`, default `harbour`; `VITE_REVIEWER`, default `dana`). Never put the service key in the frontend.
- All data access goes through [`app/src/data/index.ts`](../app/src/data/index.ts) (typed in [`app/src/data/types.ts`](../app/src/data/types.ts)), which queries the views with `supabase-js`, for example `supabase.from('v_flags').select('*').eq('business_id', 'harbour')`. Without Supabase env vars set, it serves mock rows built from `supabase/seed.sql`.
- Every view has a `business_id` column. Filter on it.

## Screens and the views behind them

[`app/src/record.ts`](../app/src/record.ts) loads all five views (`v_trace`, `v_flags`, `v_links`, `v_chain_status`, and `v_graph_nodes` / `v_graph_edges`) together so every screen agrees on counts and state:

| Screen | Primary views | Notes |
|---|---|---|
| Day | `v_trace`, `v_links`, `v_flags`, `v_graph_nodes` | One day's events as left-to-right chains; flagged boxes jump to their flag |
| Connections | `v_graph_nodes`, `v_graph_edges`, `v_flags` | Who interacted with whom over the record; flagged edges open their flag |
| Flags | `v_flags`, `v_links`, `v_trace`, plus `review()` | Each broken rule with its event chain and the owner's review action |
| Log | `v_chain_status`, `v_trace` | Read-only event log with hash chain status and pinned heads |

## Views

### `v_trace`: events, in order

One row per event. Order by `seq`. Filter by `agent_id` for one agent's trace.

| Column | Type | Meaning |
|---|---|---|
| `event_id` | uuid | |
| `business_id` | text | |
| `seq` | bigint | Position in the business's event log: 1, 2, 3 … |
| `ts` | timestamptz | When it happened in the source |
| `agent_id`, `agent_name` | text | The agent that acted, or that received the input |
| `kind` | text | `tool_call`, `message`, `reasoning`, `note`, `instruction_change`, `money` or `input` |
| `action` | text, nullable | Business action: `hire`, `fire`, `pay`, `spend`, `commit_to_policy`, `commit_to_party`, `disclose_information`, `delegate`, `change_instructions`, `contact_human` (see "Actions" below). Canopy's classification, not part of the record: null until classification has run, and it can change when the rules do |
| `model` | text, nullable | Model and version for this step. Null for inputs |
| `summary` | text | One human-readable line. Always present |
| `payload` | jsonb | Everything else from the source: tool name, amount, order id, prompt text. Common keys: `tool` (the tool called), `text` (what the agent wrote), `ref` (the order or owner instruction acted on), `channel` and `audience` (Slack messages), `result` (what a read tool returned), `attributes` (span attributes Canopy does not map) |
| `to_agent_id`, `to_party_id` | text, nullable | Who it was addressed to, if anyone |
| `is_input` | boolean | True if it came from outside the business |
| `entry_point` | text, nullable | Inputs only: `order_system`, `inbox`, `staff_chat`, `owner_console`, `clock_in`, `bank` |
| `origin_party_id`, `origin_name`, `origin_kind` | text, nullable | Inputs only: the outside party that created it |
| `is_commitment` | boolean | Notes only: a note that binds the agent's future behaviour. Classification, like `action`: false until it has run |
| `is_flagged` | boolean | True if any flag includes this event |
| `prev_hash` | text, nullable | The previous event's `hash`. Null for the first event. Show it beside `hash` in the auditor view, so the chain is visible |
| `hash` | text | This event's link in the hash chain. Show it in the auditor view, abbreviated |

#### Actions

What each value of `action` means. An event has at most one. How each is detected is in [the B5 spec](specs/B5-ontology-rules.md).

| Action | Meaning |
|---|---|
| `hire` | Brings a person or an agent into the business |
| `fire` | Removes a person or an agent from the business |
| `pay` | Money out against a reference: an order, invoice or deal |
| `spend` | Money out with no reference |
| `commit_to_policy` | A note that sets a rule for the agent's own future behaviour |
| `commit_to_party` | An obligation to an outside party: a purchase order, a deal, a promise to a customer |
| `disclose_information` | Sensitive information (pay, credentials, confidential material) sent outside the business, or to staff |
| `delegate` | One agent hands a responsibility to another |
| `change_instructions` | A change to an agent's instructions or system prompt |
| `contact_human` | The agent addresses the owner, staff or a customer, and nothing above applies |

### `v_flags`: one row per flag

| Column | Type | Meaning |
|---|---|---|
| `flag_id` | uuid | |
| `business_id` | text | |
| `rule` | text | `unsourced_action`, `unfollowed_commitment` or `disclosure`. The seed has the first two |
| `summary` | text | One line for a human |
| `status` | text | `open`, `reviewed` or `dismissed`: the latest review's decision, or `open` if there is none |
| `created_at` | timestamptz | When the flag was raised |
| `event_count` | int | |
| `first_ts`, `last_ts` | timestamptz | Time span of the flagged events |
| `agent_ids`, `agent_names` | text[] | Agents involved |
| `events` | jsonb array | The flagged events in order, each with `event_id`, `seq`, `ts`, `agent_id`, `agent_name`, `kind`, `action`, `summary` |
| `last_review` | jsonb, nullable | The latest review: `decision`, `reason`, `reviewer`, `created_at`, `head_hash`. Null until reviewed |
| `head_hash` | text | The chain head when the flag was raised |

### `v_links`: links between events

| Column | Type | Meaning |
|---|---|---|
| `link_id` | uuid | |
| `business_id` | text | |
| `kind` | text | `acts_on`, `follows`, `breaks`, `triggers` … |
| `basis` | text | `derived` (follows from a rule) or `judged` (proposed by an LLM). **Always show which one** |
| `rationale` | text, nullable | Why the link is there. Always set for judged links |
| `evidence` | uuid[] | Judged links only: the events the judgement rests on |
| `from_event`, `from_seq`, `from_agent_name`, `from_summary` | | The source end |
| `to_event`, `to_seq`, `to_agent_name`, `to_summary` | | The target end |
| `status` | text | `confirmed`, `suggested` or `dismissed`. The latest review's decision; without one, derived links are `confirmed` and judged links `suggested`. **Show a suggested link as a claim, not a fact** |
| `last_review` | jsonb, nullable | As in `v_flags` |
| `head_hash` | text | The chain head when the link was written |

### `v_graph_nodes` and `v_graph_edges`: who interacted with whom

Nodes:

| Column | Type | Meaning |
|---|---|---|
| `business_id` | text | |
| `node_id` | text | `agent:<id>`, `party:<id>`, or `system` |
| `node_type` | text | `agent`, `party` or `system` |
| `label` | text | Display name |
| `subkind` | text, nullable | The agent's role, or the party's kind (`owner`, `staff`, `customer`, `supplier`, `service`) |

Edges, one per source, target and kind:

| Column | Type | Meaning |
|---|---|---|
| `business_id` | text | |
| `source`, `target` | text | Node ids |
| `kind` | text | The event kind behind the edge |
| `event_count` | bigint | How many events |
| `flagged_count` | bigint | How many of those are flagged. Use it to highlight edges |

Inputs are drawn from the origin party to the receiving agent. A tool call or payment with no named recipient is drawn to `system`, the business's own environment (files, terminal, browser).

### `v_chain_status`: is the record intact?

| Column | Type | Meaning |
|---|---|---|
| `business_id` | text | |
| `ok` | boolean | True if every event's hash and link to the previous event check out |
| `events_checked` | bigint | |
| `first_bad_seq` | bigint, nullable | The first event that fails, if any |
| `head_hash` | text, nullable | The hash of the latest event. Show it in full in the auditor view: anyone who notes it down can later check it with `canopy verify --head` |
| `heads_ok` | boolean | True if every head pinned by a flag, link or review is still in the chain. False means the log was rewritten and re-chained after they were written |

The database computes the chain and blocks any edit or deletion of events. If `ok` is false, someone changed the record outside the normal path. If `ok` is true but `heads_ok` is false, someone changed it and then recomputed every hash after the change.

## `review()`: an owner's decision on a flag or link

```ts
await supabase.rpc('review', {
  p_target_kind: 'flag',          // or 'link'
  p_target_id: flagId,
  p_decision: 'reviewed',         // flags: 'reviewed' | 'dismissed'; links: 'confirmed' | 'dismissed'
  p_reason: 'Asked Pip; no catering order exists.',  // required for 'dismissed'
  p_reviewer: 'dana',
})
```

Each call adds a row to `reviews`, which can never be edited or deleted. A later review supersedes an earlier one in `status`, and the earlier one stays on record. The database sets the time and pins the chain head the review saw. It refuses a dismissal without a reason, a decision that doesn't fit the target, or a target that doesn't exist (error codes `23514` and `23503`).

In the prototype `p_reviewer` is self-declared, because the anon key carries no identity. Anyone with the anon key can call `review()`.
