# Canopy: data contract for the frontend

**Dated:** 5 Dec 2026
**Companion to:** [roadmap.md](roadmap.md)
**Terms:** as defined in [GLOSSARY.md](../GLOSSARY.md)

The frontend (`canopy-app`, built in Lovable) reads the Supabase views below, and nothing else. It reads with the anon key, which can select but never write. The Python pipeline in this repo writes all data.

The views are defined in [`supabase/migrations/20261205000002_read_views.sql`](../supabase/migrations/20261205000002_read_views.sql). Any change to a column here needs a new migration and an update to this page in the same commit.

Until real data is loaded, the seed ([`supabase/seed.sql`](../supabase/seed.sql)) fills every view with data. It describes one fictional café, Harbour Café, which has three agents, five outside parties, 20 events and two flags.

## Connecting from Lovable

- In Lovable, connect the project to Supabase and use the project URL and the anon (publishable) key. Never put the service key in the frontend.
- Lovable generates TypeScript types from the schema. Query the views with supabase-js, for example `supabase.from('v_flags').select('*').eq('business_id', 'harbour')`.
- Every view has a `business_id` column. Filter on it.

## Screens and the views behind them

| Screen | Reads | Notes |
|---|---|---|
| Owner's first screen | `v_flags`, `v_chain_status`, `v_graph_nodes` | Open flags first. The final design is decided late (see idea.md, Parked) |
| Flag detail | `v_flags` (one row), `v_links`, `v_trace` | The events a flag rests on, the links around them, and each link's basis |
| Trace | `v_trace` filtered by `agent_id` | One agent's events in `seq` order |
| Graph view | `v_graph_nodes`, `v_graph_edges` | Who interacted with whom |
| Auditor view | `v_chain_status`, `v_trace` | Is the record intact, plus the read-only record |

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
| `action` | text, nullable | Business action: `hire`, `fire`, `pay`, `spend`, `commit_to_policy`, `disclose_information`, `delegate`, `change_instructions`, `contact_human`. Canopy's classification, not part of the record: null until classification has run, and it can change when the rules do |
| `model` | text, nullable | Model and version for this step. Null for inputs |
| `summary` | text | One human-readable line. Always present |
| `payload` | jsonb | Everything else from the source: tool name, amount, order id, prompt text |
| `to_agent_id`, `to_party_id` | text, nullable | Who it was addressed to, if anyone |
| `is_input` | boolean | True if it came from outside the business |
| `entry_point` | text, nullable | Inputs only: `order_system`, `inbox`, `staff_chat`, `owner_console` … |
| `origin_party_id`, `origin_name`, `origin_kind` | text, nullable | Inputs only: the outside party that created it |
| `is_commitment` | boolean | Notes only: a note that binds the agent's future behaviour. Classification, like `action`: false until it has run |
| `is_flagged` | boolean | True if any flag includes this event |
| `prev_hash` | text, nullable | The previous event's `hash`. Null for the first event. Show it beside `hash` in the auditor view, so the chain is visible |
| `hash` | text | This event's link in the hash chain. Show it in the auditor view, abbreviated |

### `v_flags`: one row per flag

| Column | Type | Meaning |
|---|---|---|
| `flag_id` | uuid | |
| `business_id` | text | |
| `rule` | text | `unsourced_action`, or the second rule (still to be chosen; the seed uses `unfollowed_commitment`) |
| `summary` | text | One line for a human |
| `status` | text | `open`, `reviewed` or `dismissed` |
| `created_at` | timestamptz | When the flag was raised |
| `event_count` | int | |
| `first_ts`, `last_ts` | timestamptz | Time span of the flagged events |
| `agent_ids`, `agent_names` | text[] | Agents involved |
| `events` | jsonb array | The flagged events in order, each with `event_id`, `seq`, `ts`, `agent_id`, `agent_name`, `kind`, `action`, `summary` |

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

The database computes the chain and blocks any edit or deletion of events. If `ok` is false, someone changed the record outside the normal path.
