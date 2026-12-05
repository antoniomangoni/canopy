// Turns view rows into trace-map nodes and edges: the whole café (home) or one
// flag's path (flag detail). Pure functions over v_trace / v_flags / v_graph_nodes rows.

import type { FlagRow, GraphNode, TraceRow } from './data'
import type { MapEdge, MapNode, NodeState } from './components/TraceMap'

const PLURAL: Record<string, string> = {
  pay: 'payments', spend: 'payments with no reference', commit_to_policy: 'rules written down',
  commit_to_party: 'orders placed', disclose_information: 'disclosures', delegate: 'handovers',
  change_instructions: 'instruction changes', contact_human: 'messages to people',
  hire: 'hires', fire: 'dismissals',
  tool_call: 'tool uses', message: 'messages', money: 'payments', note: 'notes',
  instruction_change: 'instruction changes',
}

/** Sub-line words: what kind of thing it was, in plain words (design system 13). */
const WORD: Record<string, string> = {
  contact_human: 'message', commit_to_party: 'order', commit_to_policy: 'rule',
  change_instructions: 'instructions', disclose_information: 'disclosure',
  instruction_change: 'instructions', tool_call: 'tool', money: 'payment',
}
const word = (what: string) => WORD[what] ?? what

const isSystem =(t: TraceRow) => t.kind === 'tool_call' && !t.to_party_id && !t.to_agent_id

function roleOf(nodes: GraphNode[], agentId: string): string {
  return nodes.find((n) => n.node_id === `agent:${agentId}`)?.subkind ?? 'who'
}

function actionState(t: TraceRow, flagged: boolean): NodeState {
  if (t.payload.confidential === true) return 'confidential'
  if (flagged && t.kind !== 'reasoning' && t.kind !== 'note') return 'flagged'
  if (t.is_commitment) return 'commitment'
  if (isSystem(t)) return 'system'
  return 'normal'
}

/** Home: every input source → every agent → what they did, grouped. */
export function homeMap(trace: TraceRow[], graph: GraphNode[]): { nodes: MapNode[]; edges: MapEdge[] } {
  const nodes = new Map<string, MapNode>()
  const edges = new Map<string, MapEdge>()
  const addEdge = (from: string, to: string, hot: boolean) => {
    const k = `${from}>${to}`
    const prev = edges.get(k)
    edges.set(k, { from, to, hot: hot || prev?.hot })
  }
  const groups = new Map<string, TraceRow[]>()

  for (const t of trace) {
    const agentNode = `a:${t.agent_id}`
    if (!nodes.has(agentNode)) {
      nodes.set(agentNode, { id: agentNode, col: 1, sub: roleOf(graph, t.agent_id), label: t.agent_name, state: 'normal' })
    }
    if (t.is_input) {
      const id = `in:${t.origin_party_id}:${t.agent_id}`
      const n = nodes.get(id)
      const count = n ? Number(n.sub.match(/×(\d+)/)?.[1] ?? 1) + 1 : 1
      nodes.set(id, {
        id, col: 0, state: 'input',
        sub: `in · from ${t.origin_kind ?? 'outside'}${count > 1 ? ` · ×${count}` : ''}`,
        label: t.origin_name ?? 'Unknown',
      })
      addEdge(id, agentNode, t.is_flagged)
    } else if (t.kind !== 'reasoning') {
      const label = t.action ?? t.kind
      const k = `${t.agent_id}|${label}|${t.is_flagged}|${isSystem(t)}`
      groups.set(k, [...(groups.get(k) ?? []), t])
    }
  }

  for (const [k, rows] of groups) {
    const first = rows[0]
    const what = first.action ?? first.kind
    const flagged = rows.some((r) => r.is_flagged)
    const id = `do:${k}`
    nodes.set(id, {
      id, col: 2,
      sub: `${roleOf(graph, first.agent_id)} · ${word(what)}`,
      label: rows.length === 1 ? first.summary : `${rows.length} ${PLURAL[what] ?? what}`,
      state: actionState(first, flagged),
    })
    addEdge(`a:${first.agent_id}`, id, flagged)
  }

  // Order every column by agent, so each agent's inputs and actions sit level with it
  // and edges cross as little as possible.
  const agentOrder = [...new Set(trace.map((t) => t.agent_id))]
  const ownerOf = (n: MapNode) => {
    const hit = [...edges.values()].find((e) => e.from === n.id || e.to === n.id)
    const agentNode = n.col === 1 ? n.id : hit ? (n.col === 0 ? hit.to : hit.from) : ''
    return agentOrder.indexOf(agentNode.replace(/^a:/, ''))
  }
  const ordered = [...nodes.values()].sort((a, b) =>
    a.col - b.col || ownerOf(a) - ownerOf(b) || Number(b.state === 'flagged') - Number(a.state === 'flagged'))
  return { nodes: ordered, edges: [...edges.values()] }
}

/** Flag detail: only the flagged path, with the rule's pattern (design system 10.5). */
export function flagMap(flag: FlagRow, trace: TraceRow[], graph: GraphNode[]): { nodes: MapNode[]; edges: MapEdge[] } {
  const byId = new Map(trace.map((t) => [t.event_id, t]))
  const rows = flag.events.map((e) => byId.get(e.event_id)).filter((t): t is TraceRow => !!t)
  const nodes: MapNode[] = []
  const edges: MapEdge[] = []

  for (const agentId of flag.agent_ids) {
    const name = rows.find((r) => r.agent_id === agentId)?.agent_name ?? agentId
    nodes.push({ id: `a:${agentId}`, col: 1, sub: roleOf(graph, agentId), label: name, state: 'normal' })
  }

  const inputs = rows.filter((r) => r.is_input)
  for (const r of inputs) {
    nodes.push({ id: r.event_id, col: 0, sub: `in · from ${r.origin_kind ?? 'outside'}`, label: r.summary, state: 'input' })
    edges.push({ from: r.event_id, to: `a:${r.agent_id}`, hot: true })
  }
  if (flag.rule === 'unsourced_action' && inputs.length === 0) {
    nodes.push({ id: 'seed', col: 0, sub: '', label: '', state: 'seed' })
    for (const agentId of flag.agent_ids) edges.push({ from: 'seed', to: `a:${agentId}`, hot: true })
  }

  for (const r of rows.filter((x) => !x.is_input)) {
    nodes.push({
      id: r.event_id, col: 2,
      sub: `${roleOf(graph, r.agent_id)} · ${word(r.action ?? r.kind)}`,
      label: r.summary,
      state: r.is_commitment ? 'commitment' : actionState(r, true),
    })
    edges.push({ from: `a:${r.agent_id}`, to: r.event_id, hot: true })
  }

  if (flag.rule === 'unfollowed_commitment') {
    const commitment = rows.find((r) => r.is_commitment || r.kind === 'note')
    if (commitment) {
      nodes.push({ id: 'ghost', col: 3, sub: 'nothing followed', label: 'The rule applied', state: 'ghost' })
      edges.push({ from: commitment.event_id, to: 'ghost', dashed: true })
    }
  }

  return { nodes, edges }
}
