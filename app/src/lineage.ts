// Turns the event log into chains: groups of events that descend from one another,
// laid out left to right from where they started. A chain joins events that
// share a link (not "breaks", which names a rule instead), that one agent did in
// one sitting, that an agent handed to another, or that one flag covers.

import type { FlagRow, GraphNode, LinkRow, TraceRow } from './data'

/** One agent's steps closer together than this are one sitting. */
const SITTING_MS = 15 * 60 * 1000
/** A message to another agent joins that agent's next step within this window. */
const HANDOFF_MS = 2 * 60 * 60 * 1000

export type NodeKind = 'event' | 'no-input' | 'missing'

export interface LNode {
  id: string
  kind: NodeKind
  event?: TraceRow
  label: string
  sub: string
  flag?: FlagRow
  col: number
  row: number
}

export interface LEdge {
  from: string
  to: string
  style: 'solid' | 'judged' | 'missing'
  hot: boolean
}

export interface Chain {
  id: string
  nodes: LNode[]
  edges: LEdge[]
  flags: FlagRow[]
  days: Set<string>
  first: TraceRow
  cols: number
  rows: number
}

export interface Names {
  agent: (id: string | null) => string
  party: (id: string | null) => string
}

export function namesFrom(nodes: GraphNode[]): Names {
  const short = (s: string) => s.replace(/\s*\(.*\)\s*$/, '')
  const m = new Map(nodes.map((n) => [n.node_id, short(n.label)]))
  return {
    agent: (id) => (id ? m.get(`agent:${id}`) ?? id : ''),
    party: (id) => (id ? m.get(`party:${id}`) ?? id : ''),
  }
}

export const dayKey = (ts: string) => ts.slice(0, 10)
const shortDay = (ts: string) =>
  new Intl.DateTimeFormat('en-GB', { weekday: 'short', day: 'numeric' }).format(new Date(ts))

const ENTRY: Record<string, string> = {
  order_system: 'order', inbox: 'inbox', staff_chat: 'staff chat',
  owner_console: 'owner', clock_in: 'clock-in', bank: 'bank',
}

const money = (e: TraceRow) => {
  const n = e.payload.amount_eur
  return typeof n === 'number' ? `€${n.toLocaleString('en-GB')}` : ''
}

/** A few words for what the event was. The full summary shows on click. */
export function shortLabel(e: TraceRow, n: Names): string {
  const to = e.to_party_id ? n.party(e.to_party_id) : n.agent(e.to_agent_id)
  const ref = e.payload.order_id ?? e.payload.ref
  if (e.is_input) return `${ref ? `#${ref} · ` : ''}from ${e.origin_name?.replace(/\s*\(.*\)/, '') ?? 'outside'}`
  switch (e.action) {
    case 'pay': return `Paid ${money(e)} ${to ? `to ${to}` : ''}`.trim()
    case 'spend': return `Spent ${money(e)} ${to ? `at ${to}` : ''}`.trim()
    case 'commit_to_policy': return 'Set a rule'
    case 'commit_to_party': return `Committed to ${to || 'a party'}`
    case 'disclose_information': return `Shared with ${to || 'someone'}`
    case 'delegate': return `Handed work to ${to}`
    case 'change_instructions': return `Changed ${to}'s instructions`
    case 'contact_human': return `Messaged ${to}`
    case 'hire': return `Hired ${to}`
    case 'fire': return `Let ${to} go`
  }
  switch (e.kind) {
    case 'reasoning': return 'Reasoned'
    case 'note': return 'Wrote a note'
    case 'message': return `Messaged ${to}`
    case 'money': return `Moved ${money(e)}`
    case 'instruction_change': return `Changed ${to}'s instructions`
    case 'tool_call': return String(e.payload.tool ?? 'Used a tool')
  }
  return e.kind
}

export function subLine(e: TraceRow): string {
  if (e.is_input) return `in · ${ENTRY[e.entry_point ?? ''] ?? e.entry_point ?? 'outside'}`
  return `${e.agent_name.toLowerCase()} · ${e.action ?? e.kind}`
}

export function buildChains(
  trace: TraceRow[], links: LinkRow[], flags: FlagRow[], names: Names,
): Chain[] {
  const events = [...trace].sort((a, b) => a.seq - b.seq)
  const byId = new Map(events.map((e) => [e.event_id, e]))
  const seqOf = (id: string) => byId.get(id)?.seq ?? 0

  // --- Union-find over events
  const parent = new Map(events.map((e) => [e.event_id, e.event_id]))
  const find = (x: string): string => {
    const p = parent.get(x)!
    if (p === x) return x
    const r = find(p)
    parent.set(x, r)
    return r
  }
  const union = (a: string, b: string) => {
    if (byId.has(a) && byId.has(b)) parent.set(find(a), find(b))
  }

  // --- Edges, always earlier → later
  const edges: LEdge[] = []
  const incoming = new Set<string>()
  const addEdge = (a: string, b: string, style: LEdge['style']) => {
    if (!byId.has(a) || !byId.has(b) || a === b) return
    const [from, to] = seqOf(a) < seqOf(b) ? [a, b] : [b, a]
    if (edges.some((e) => e.from === from && e.to === to)) return
    edges.push({ from, to, style, hot: false })
    incoming.add(to)
    union(from, to)
  }

  for (const l of links) {
    if (l.status === 'dismissed' || l.kind === 'breaks') continue
    addEdge(l.from_event, l.to_event, l.basis === 'judged' ? 'judged' : 'solid')
  }

  const lastByAgent = new Map<string, TraceRow>()
  const pendingHandoff = new Map<string, TraceRow>()
  for (const e of events) {
    const t = Date.parse(e.ts)
    const prev = lastByAgent.get(e.agent_id)
    const handoff = pendingHandoff.get(e.agent_id)
    if (!e.is_input && !incoming.has(e.event_id)) {
      if (handoff && t - Date.parse(handoff.ts) <= HANDOFF_MS) addEdge(handoff.event_id, e.event_id, 'solid')
      else if (prev && t - Date.parse(prev.ts) <= SITTING_MS) addEdge(prev.event_id, e.event_id, 'solid')
    }
    pendingHandoff.delete(e.agent_id)
    if (e.to_agent_id) pendingHandoff.set(e.to_agent_id, e)
    lastByAgent.set(e.agent_id, e)
  }

  // Every kept flag holds its events in one chain; only open ones colour them.
  const flagOf = new Map<string, FlagRow>()
  const allFlagsOf = new Map<string, FlagRow[]>()
  for (const f of flags) {
    if (f.status === 'dismissed') continue
    for (const fe of f.events) {
      if (f.status === 'open') flagOf.set(fe.event_id, f)
      allFlagsOf.set(fe.event_id, [...(allFlagsOf.get(fe.event_id) ?? []), f])
    }
    for (let i = 1; i < f.events.length; i++) union(f.events[0].event_id, f.events[i].event_id)
  }

  // --- Group into chains
  const groups = new Map<string, TraceRow[]>()
  for (const e of events) {
    const r = find(e.event_id)
    groups.set(r, [...(groups.get(r) ?? []), e])
  }

  const chains: Chain[] = []
  for (const [root, evs] of groups) {
    const ids = new Set(evs.map((e) => e.event_id))
    const cEdges = edges.filter((e) => ids.has(e.from)).map((e) => ({ ...e }))
    // Over several days, inputs say which day they came in.
    const multiDay = new Set(evs.map((e) => dayKey(e.ts))).size > 1
    const nodes: LNode[] = evs.map((e) => ({
      id: e.event_id, kind: 'event', event: e,
      label: multiDay && e.is_input ? `${shortLabel(e, names)} · ${shortDay(e.ts)}` : shortLabel(e, names),
      sub: subLine(e),
      flag: flagOf.get(e.event_id), col: 0, row: 0,
    }))
    const cFlags = [...new Set(evs.flatMap((e) => allFlagsOf.get(e.event_id) ?? []))]

    // Where it broke: a dotted ring before an unsourced action, a dashed box after an unfollowed rule.
    for (const f of cFlags.filter((x) => x.status === 'open')) {
      const first = f.events[0].event_id
      const last = f.events[f.events.length - 1].event_id
      // When the chain is cut to one day, mark the break only on the day it happened.
      if (f.rule === 'unsourced_action' && ids.has(first)) {
        const id = `no-input:${f.flag_id}`
        nodes.unshift({ id, kind: 'no-input', label: 'No input found', sub: 'nothing came before', flag: f, col: 0, row: 0 })
        cEdges.push({ from: id, to: first, style: 'missing', hot: true })
      } else if (f.rule === 'unfollowed_commitment' && ids.has(last)) {
        const id = `missing:${f.flag_id}`
        nodes.push({ id, kind: 'missing', label: 'Nothing followed', sub: 'rule not applied', flag: f, col: 0, row: 0 })
        cEdges.push({ from: last, to: id, style: 'missing', hot: true })
      }
    }
    for (const e of cEdges) {
      if (flagOf.has(e.from) && flagOf.has(e.to)) e.hot = true
    }

    layout(nodes, cEdges)
    chains.push({
      id: root,
      nodes,
      edges: cEdges,
      flags: cFlags,
      days: new Set(evs.map((e) => dayKey(e.ts))),
      first: evs[0],
      cols: Math.max(...nodes.map((n) => n.col)) + 1,
      rows: Math.max(...nodes.map((n) => n.row)) + 1,
    })
  }
  return chains.sort((a, b) => a.first.seq - b.first.seq)
}

/** Column = longest path from a root. Row = the parent's row if free, else the next free one. */
function layout(nodes: LNode[], edges: LEdge[]) {
  const parents = new Map<string, string[]>()
  for (const e of edges) parents.set(e.to, [...(parents.get(e.to) ?? []), e.from])
  const byId = new Map(nodes.map((n) => [n.id, n]))
  const colOf = new Map<string, number>()
  const col = (id: string, seen = new Set<string>()): number => {
    if (colOf.has(id)) return colOf.get(id)!
    if (seen.has(id)) return 0
    seen.add(id)
    const ps = (parents.get(id) ?? []).filter((p) => byId.has(p))
    const c = ps.length ? Math.max(...ps.map((p) => col(p, seen) + 1)) : 0
    colOf.set(id, c)
    return c
  }
  const used = new Map<number, Set<number>>()
  for (const n of nodes) {
    n.col = col(n.id)
    const ps = (parents.get(n.id) ?? []).map((p) => byId.get(p)).filter((p): p is LNode => !!p)
    let r = ps.length ? Math.min(...ps.map((p) => p.row)) : 0
    const taken = used.get(n.col) ?? new Set<number>()
    if (!ps.length) while ([...used.values()].some((s) => s.has(r))) r++
    while (taken.has(r)) r++
    n.row = r
    taken.add(r)
    used.set(n.col, taken)
  }
}
