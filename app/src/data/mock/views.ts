// Builds view rows from the seed tables the way the SQL views do
// (supabase/migrations/*_read_views.sql and *_canonical_hash_reviews_heads.sql).
// Hashes here are stand-ins, not the database's canonical hash: the mock only
// needs the chain to look like one.

import type {
  ChainStatus, FlagRow, GraphEdge, GraphNode, LinkRow, LinkStatus, Review, TraceRow,
} from '../types'
import {
  BUSINESS, agents, classifications, events, flags, links, parties, reviews,
} from './seed'

function fakeHash(input: string): string {
  // FNV-1a, stretched to 64 hex characters. Stand-in only.
  let out = ''
  let h = 0x811c9dc5
  for (let round = 0; out.length < 64; round++) {
    for (const ch of input + round) {
      h ^= ch.charCodeAt(0)
      h = Math.imul(h, 0x01000193) >>> 0
    }
    out += h.toString(16).padStart(8, '0')
  }
  return out.slice(0, 64)
}

const agentById = new Map(agents.map((a) => [a.id, a]))
const partyById = new Map(parties.map((p) => [p.id, p]))
const classById = new Map(classifications.map((c) => [c.event_id, c]))

function flaggedIds(): Set<string> {
  return new Set(flags.flatMap((f) => f.event_ids))
}

export function traceRows(): TraceRow[] {
  const flagged = flaggedIds()
  let prev: string | null = null
  return events.map((e, i) => {
    const hash = fakeHash(`${prev ?? ''}|${e.id}`)
    const origin = e.origin_party_id ? partyById.get(e.origin_party_id) : undefined
    const cls = classById.get(e.id)
    const { summary, ...rest } = e.payload
    const row: TraceRow = {
      event_id: e.id,
      business_id: BUSINESS.id,
      seq: i + 1,
      ts: e.ts,
      agent_id: e.agent_id,
      agent_name: agentById.get(e.agent_id)?.name ?? e.agent_id,
      kind: e.kind,
      action: cls?.action ?? null,
      model: e.model,
      summary,
      payload: { summary, ...rest },
      to_agent_id: e.to_agent_id,
      to_party_id: e.to_party_id,
      is_input: e.kind === 'input',
      entry_point: e.entry_point,
      origin_party_id: e.origin_party_id,
      origin_name: origin?.name ?? null,
      origin_kind: origin?.kind ?? null,
      is_commitment: cls?.is_commitment ?? false,
      is_flagged: flagged.has(e.id),
      prev_hash: prev,
      hash,
    }
    prev = hash
    return row
  })
}

function headHash(): string {
  const rows = traceRows()
  return rows[rows.length - 1].hash
}

function latestReview(kind: 'flag' | 'link', id: string): Review | null {
  const mine = reviews.filter((r) => r.target_kind === kind && r.target_id === id)
  if (mine.length === 0) return null
  const r = mine[mine.length - 1]
  return { decision: r.decision, reason: r.reason, reviewer: r.reviewer, created_at: r.created_at, head_hash: headHash() }
}

export function flagRows(): FlagRow[] {
  const bySeq = new Map(traceRows().map((t) => [t.event_id, t]))
  const head = headHash()
  return flags.map((f) => {
    const evs = f.event_ids.map((id) => bySeq.get(id)!).sort((a, b) => a.seq - b.seq)
    const last = latestReview('flag', f.id)
    const agentIds = [...new Set(evs.map((e) => e.agent_id))]
    return {
      flag_id: f.id,
      business_id: BUSINESS.id,
      rule: f.rule,
      summary: f.summary,
      status: (last?.decision as FlagRow['status']) ?? 'open',
      created_at: f.created_at,
      event_count: evs.length,
      first_ts: evs[0].ts,
      last_ts: evs[evs.length - 1].ts,
      agent_ids: agentIds,
      agent_names: agentIds.map((a) => agentById.get(a)?.name ?? a),
      events: evs.map((e) => ({
        event_id: e.event_id, seq: e.seq, ts: e.ts, agent_id: e.agent_id,
        agent_name: e.agent_name, kind: e.kind, action: e.action, summary: e.summary,
      })),
      last_review: last,
      head_hash: head,
    }
  })
}

export function linkRows(): LinkRow[] {
  const bySeq = new Map(traceRows().map((t) => [t.event_id, t]))
  const head = headHash()
  return links.map((l) => {
    const from = bySeq.get(l.from_event)!
    const to = bySeq.get(l.to_event)!
    const last = latestReview('link', l.id)
    const status: LinkStatus = (last?.decision as LinkStatus)
      ?? (l.basis === 'derived' ? 'confirmed' : 'suggested')
    return {
      link_id: l.id,
      business_id: BUSINESS.id,
      kind: l.kind,
      basis: l.basis,
      rationale: l.rationale,
      evidence: l.evidence,
      from_event: l.from_event, from_seq: from.seq, from_agent_name: from.agent_name, from_summary: from.summary,
      to_event: l.to_event, to_seq: to.seq, to_agent_name: to.agent_name, to_summary: to.summary,
      status,
      last_review: last,
      head_hash: head,
    }
  })
}

export function chainStatus(): ChainStatus {
  const rows = traceRows()
  return {
    business_id: BUSINESS.id,
    ok: true,
    events_checked: rows.length,
    first_bad_seq: null,
    head_hash: rows[rows.length - 1].hash,
    heads_ok: true,
  }
}

export function graphNodes(): GraphNode[] {
  return [
    ...agents.map((a): GraphNode => ({
      business_id: BUSINESS.id, node_id: `agent:${a.id}`, node_type: 'agent', label: a.name, subkind: a.role,
    })),
    ...parties.map((p): GraphNode => ({
      business_id: BUSINESS.id, node_id: `party:${p.id}`, node_type: 'party', label: p.name, subkind: p.kind,
    })),
    { business_id: BUSINESS.id, node_id: 'system', node_type: 'system', label: 'The café’s systems', subkind: null },
  ]
}

export function graphEdges(): GraphEdge[] {
  const counts = new Map<string, GraphEdge>()
  for (const t of traceRows()) {
    let source: string
    let target: string
    if (t.is_input && t.origin_party_id) {
      source = `party:${t.origin_party_id}`
      target = `agent:${t.agent_id}`
    } else if (t.to_agent_id) {
      source = `agent:${t.agent_id}`
      target = `agent:${t.to_agent_id}`
    } else if (t.to_party_id) {
      source = `agent:${t.agent_id}`
      target = `party:${t.to_party_id}`
    } else if (t.kind === 'tool_call' || t.kind === 'money') {
      source = `agent:${t.agent_id}`
      target = 'system'
    } else {
      continue
    }
    const key = `${source}|${target}|${t.kind}`
    const edge = counts.get(key) ?? {
      business_id: BUSINESS.id, source, target, kind: t.kind, event_count: 0, flagged_count: 0,
    }
    edge.event_count += 1
    if (t.is_flagged) edge.flagged_count += 1
    counts.set(key, edge)
  }
  return [...counts.values()]
}

/** In-memory review(), with the same refusals as the database function. */
export function addReview(
  targetKind: 'flag' | 'link', targetId: string, decision: string, reason: string | undefined, reviewer: string,
): void {
  const allowed = targetKind === 'flag' ? ['reviewed', 'dismissed'] : ['confirmed', 'dismissed']
  if (!allowed.includes(decision)) throw new Error(`A ${targetKind} can't be marked ${decision}.`)
  if (decision === 'dismissed' && !reason?.trim()) throw new Error('A dismissal needs a reason.')
  const exists = targetKind === 'flag'
    ? flags.some((f) => f.id === targetId)
    : links.some((l) => l.id === targetId)
  if (!exists) throw new Error(`No such ${targetKind}.`)
  reviews.push({
    target_kind: targetKind, target_id: targetId, decision, reason: reason?.trim() || null,
    reviewer, created_at: new Date().toISOString(),
  })
}

export { BUSINESS }
