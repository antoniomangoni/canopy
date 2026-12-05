// Who talks to whom, over the whole record. Agents sit on the inner ring, the
// outside parties and the café's own systems on the outer one.

import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { GraphNode, TraceRow } from '../data'
import type { Record } from '../record'

const SIZE = 520
const C = SIZE / 2

interface Pair { a: string; b: string; count: number; flagged: number }

/** The two nodes an event connects, the way v_graph_edges draws it. */
function ends(t: TraceRow): [string, string] | null {
  if (t.is_input && t.origin_party_id) return [`party:${t.origin_party_id}`, `agent:${t.agent_id}`]
  if (t.to_agent_id) return [`agent:${t.agent_id}`, `agent:${t.to_agent_id}`]
  if (t.to_party_id) return [`agent:${t.agent_id}`, `party:${t.to_party_id}`]
  if (t.kind === 'tool_call' || t.kind === 'money') return [`agent:${t.agent_id}`, 'system']
  return null
}
const pairKey = (x: string, y: string) => [x, y].sort().join('|')

export function Connections({ record }: { record: Record }) {
  const [focus, setFocus] = useState<string | null>(null)
  const navigate = useNavigate()
  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => { if (ev.key === 'Escape') setFocus(null) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  // Which open flag sits on each connection, so a red line leads to its issue.
  const flagOnPair = new Map<string, string>()
  for (const f of record.flags) {
    if (f.status !== 'open') continue
    for (const fe of f.events) {
      const t = record.trace.find((r) => r.event_id === fe.event_id)
      const e = t && ends(t)
      if (e && !flagOnPair.has(pairKey(...e))) flagOnPair.set(pairKey(...e), f.flag_id)
    }
  }
  const openFlag = (p: Pair) => {
    const id = flagOnPair.get(`${p.a}|${p.b}`)
    if (id) navigate(`/flags?flag=${id}`)
  }

  // One line per pair of nodes, whichever way the events went.
  const pairs = new Map<string, Pair>()
  for (const e of record.edges) {
    const [a, b] = [e.source, e.target].sort()
    const p = pairs.get(`${a}|${b}`) ?? { a, b, count: 0, flagged: 0 }
    p.count += e.event_count
    p.flagged += e.flagged_count
    pairs.set(`${a}|${b}`, p)
  }
  const used = new Set([...pairs.values()].flatMap((p) => [p.a, p.b]))
  const nodes = record.nodes.filter((n) => used.has(n.node_id))
  const pos = place(nodes, [...pairs.values()])
  const max = Math.max(...[...pairs.values()].map((p) => p.count))
  const touches = (p: Pair) => !focus || p.a === focus || p.b === focus
  const label = (id: string) => record.nodes.find((n) => n.node_id === id)?.label ?? id

  // Frame the drawing on what is there, so it sits in the middle of its card.
  const xs = [...pos.values()].map((p) => p.x), ys = [...pos.values()].map((p) => p.y)
  const box = { x: Math.min(...xs) - 110, y: Math.min(...ys) - 44, w: Math.max(...xs) - Math.min(...xs) + 220, h: Math.max(...ys) - Math.min(...ys) + 88 }
  const toggle = (id: string) => setFocus(focus === id ? null : id)

  if (pairs.size === 0) return <><div className="page-head"><h1>Connections</h1></div><p className="empty">No one has talked to anyone yet.</p></>

  const list = [...pairs.values()].filter(touches).sort((x, y) => y.flagged - x.flagged || y.count - x.count)

  return (
    <>
      <div className="page-head"><h1>Connections</h1></div>
      <p className="verdict">{nodes.length} parties · {pairs.size} connections · all time · click a node to see only its connections</p>
      <div className="split">
        <div className="card graph">
          <svg viewBox={`${box.x} ${box.y} ${box.w} ${box.h}`} role="group" aria-label="Who talks to whom"
            onClick={(ev) => { if (ev.target === ev.currentTarget) setFocus(null) }}>
            {[...pairs.values()].map((p) => {
              const s = pos.get(p.a)!, t = pos.get(p.b)!
              const mx = (s.x + t.x) / 2 + (C - (s.x + t.x) / 2) * 0.25
              const my = (s.y + t.y) / 2 + (C - (s.y + t.y) / 2) * 0.25
              const d = `M${s.x},${s.y} Q${mx},${my} ${t.x},${t.y}`
              const hot = flagOnPair.has(`${p.a}|${p.b}`)
              return (
                <g key={`${p.a}|${p.b}`} opacity={touches(p) ? 1 : 0.12}>
                  <path d={d} fill="none" stroke={hot ? 'var(--coral)' : 'var(--edge)'}
                    strokeWidth={1 + 2.5 * (p.count / max)} />
                  {hot && (
                    <path d={d} fill="none" stroke="transparent" strokeWidth={14} className="gedge-hit"
                      onClick={() => openFlag(p)}>
                      <title>Open the flag on this connection</title>
                    </path>
                  )}
                </g>
              )
            })}
            {nodes.map((n) => {
              const { x, y } = pos.get(n.node_id)!
              const r = n.node_type === 'agent' ? 9 : 6
              const dim = focus && focus !== n.node_id && ![...pairs.values()].some((p) => touches(p) && (p.a === n.node_id || p.b === n.node_id))
              return (
                <g
                  key={n.node_id}
                  className="gnode"
                  opacity={dim ? 0.25 : 1}
                  onClick={() => toggle(n.node_id)}
                  onKeyDown={(ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); toggle(n.node_id) } }}
                  role="button"
                  aria-pressed={focus === n.node_id}
                  aria-label={`${n.label}${n.subkind ? `, ${n.subkind}` : ''}`}
                  tabIndex={0}
                >
                  <circle cx={x} cy={y} r={r}
                    className={n.node_type === 'agent' ? 'gnode-agent' : n.node_type === 'system' ? 'gnode-system' : 'gnode-party'}
                    strokeWidth={focus === n.node_id ? 2.5 : 1.2} />
                  <NodeLabel x={x} y={y} r={r} side={n.node_type === 'agent'} name={n.label.replace(/\s*\(.*\)/, '')} role={role(n)} />
                </g>
              )
            })}
          </svg>
        </div>
        <div className="card">
          <p className="overline">{focus ? label(focus) : 'All connections'}</p>
          {focus && <button type="button" className="link quiet-btn" onClick={() => setFocus(null)}>Show all</button>}
          <ul className="pairs">
            {list.map((p) => (
              <li key={`${p.a}|${p.b}`} className={flagOnPair.has(`${p.a}|${p.b}`) ? 'pair-flag' : ''}
                onClick={() => openFlag(p)}>
                <span>{label(p.a)} ↔ {label(p.b)}</span>
                <span className="mono">{p.count}{flagOnPair.has(`${p.a}|${p.b}`) ? ` · ${p.flagged} flagged →` : ''}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </>
  )
}

/** Name and role on the side of the node facing away from the middle, clear of the lines. */
function NodeLabel({ x, y, r, side, name, role }: { x: number; y: number; r: number; side: boolean; name: string; role: string }) {
  const dx = x - C, dy = y - C
  const len = Math.hypot(dx, dy) || 1
  const ux = dx / len, uy = len < 1 ? 1 : dy / len
  // AIs sit inside the web of lines, so their label goes beside them, outward.
  if (side) {
    const left = ux < -0.1
    return (
      <>
        <text x={left ? x - r - 6 : x + r + 6} y={y - 1} textAnchor={left ? 'end' : 'start'} className="gnode-label">{name}</text>
        <text x={left ? x - r - 6 : x + r + 6} y={y + 11} textAnchor={left ? 'end' : 'start'} className="gnode-sub">{role}</text>
      </>
    )
  }
  const anchor = ux > 0.35 ? 'start' : ux < -0.35 ? 'end' : 'middle'
  const lx = x + ux * (r + 8)
  // Labels above a node sit with their last line nearest it; below, the first.
  const ly = uy < -0.35 ? y - r - 22 : uy > 0.35 ? y + r + 12 : y - 2
  return (
    <>
      <text x={lx} y={ly} textAnchor={anchor} className="gnode-label">{name}</text>
      <text x={lx} y={ly + 12} textAnchor={anchor} className="gnode-sub">{role}</text>
    </>
  )
}

/** What the node is: an AI's role, or what kind of outside party. */
function role(n: GraphNode): string {
  if (n.node_type === 'agent') return `AI · ${n.subkind ?? 'agent'}`
  if (n.node_type === 'system') return 'files, tools, bank'
  return n.subkind ?? 'outside'
}

function place(nodes: GraphNode[], pairs: Pair[]) {
  const pos = new Map<string, { x: number; y: number }>()
  const ring = (list: GraphNode[], r: number, offset: number) => list.forEach((n, i) => {
    const a = offset + (2 * Math.PI * i) / list.length - Math.PI / 2
    pos.set(n.node_id, { x: C + r * Math.cos(a), y: C + r * Math.sin(a) })
  })
  const agents = nodes.filter((n) => n.node_type === 'agent')
  if (agents.length === 1) pos.set(agents[0].node_id, { x: C, y: C })
  else ring(agents, 80, 0)

  // Outside parties go round the outer ring in the order of the agents they talk to,
  // so lines stay short and don't cross the middle.
  const angle = (id: string) => {
    const p = pos.get(id)!
    return Math.atan2(p.y - C, p.x - C)
  }
  const want = (n: GraphNode) => {
    const near = pairs.flatMap((p) => (p.a === n.node_id ? [p.b] : p.b === n.node_id ? [p.a] : []))
      .filter((id) => id.startsWith('agent:') && pos.has(id))
    if (!near.length) return 0
    const sx = near.reduce((s, id) => s + Math.cos(angle(id)), 0)
    const sy = near.reduce((s, id) => s + Math.sin(angle(id)), 0)
    return Math.atan2(sy, sx)
  }
  const outer = nodes.filter((n) => n.node_type !== 'agent')
    .map((n) => ({ n, a: want(n) })).sort((x, y) => x.a - y.a).map((o) => o.n)
  const start = outer.length ? want(outer[0]) + Math.PI / 2 : 0
  ring(outer, 200, start)
  return pos
}
