// Row types for the Supabase views the app reads. One type per view, columns as
// in docs/data-contract.md. If the contract changes, change these in the same commit.

export type EventKind =
  | 'tool_call' | 'message' | 'reasoning' | 'note'
  | 'instruction_change' | 'money' | 'input'

export type Action =
  | 'hire' | 'fire' | 'pay' | 'spend' | 'commit_to_policy' | 'commit_to_party'
  | 'disclose_information' | 'delegate' | 'change_instructions' | 'contact_human'

export type FlagRule = 'unsourced_action' | 'unfollowed_commitment' | 'disclosure'
export type FlagStatus = 'open' | 'reviewed' | 'dismissed'
export type LinkStatus = 'confirmed' | 'suggested' | 'dismissed'

export interface Review {
  decision: string
  reason: string | null
  reviewer: string
  created_at: string
  head_hash: string
}

/** v_trace: one row per event, ordered by seq. */
export interface TraceRow {
  event_id: string
  business_id: string
  seq: number
  ts: string
  agent_id: string
  agent_name: string
  kind: EventKind
  action: Action | null
  model: string | null
  summary: string
  payload: Record<string, unknown>
  to_agent_id: string | null
  to_party_id: string | null
  is_input: boolean
  entry_point: string | null
  origin_party_id: string | null
  origin_name: string | null
  origin_kind: string | null
  is_commitment: boolean
  is_flagged: boolean
  prev_hash: string | null
  hash: string
}

export interface FlagEvent {
  event_id: string
  seq: number
  ts: string
  agent_id: string
  agent_name: string
  kind: EventKind
  action: Action | null
  summary: string
}

/** v_flags: one row per flag. */
export interface FlagRow {
  flag_id: string
  business_id: string
  rule: FlagRule
  summary: string
  status: FlagStatus
  created_at: string
  event_count: number
  first_ts: string
  last_ts: string
  agent_ids: string[]
  agent_names: string[]
  events: FlagEvent[]
  last_review: Review | null
  head_hash: string
}

/** v_links: links between events. Always show basis; show suggested links as claims. */
export interface LinkRow {
  link_id: string
  business_id: string
  kind: string
  basis: 'derived' | 'judged'
  rationale: string | null
  evidence: string[]
  from_event: string
  from_seq: number
  from_agent_name: string
  from_summary: string
  to_event: string
  to_seq: number
  to_agent_name: string
  to_summary: string
  status: LinkStatus
  last_review: Review | null
  head_hash: string
}

export interface GraphNode {
  business_id: string
  node_id: string
  node_type: 'agent' | 'party' | 'system'
  label: string
  subkind: string | null
}

export interface GraphEdge {
  business_id: string
  source: string
  target: string
  kind: EventKind
  event_count: number
  flagged_count: number
}

/** v_chain_status: is the record intact? */
export interface ChainStatus {
  business_id: string
  ok: boolean
  events_checked: number
  first_bad_seq: number | null
  head_hash: string | null
  heads_ok: boolean
}

export interface ReviewInput {
  targetKind: 'flag' | 'link'
  targetId: string
  decision: 'reviewed' | 'dismissed' | 'confirmed'
  reason?: string
  reviewer: string
}
