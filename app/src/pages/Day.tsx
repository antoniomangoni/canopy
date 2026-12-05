// One day, as chains read left to right: where each started, then every step
// after it, with who did it on each box. Only that day's events. A flagged box
// opens its flag.

import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import type { FlagRow } from '../data'
import { fmtDay, fmtTime } from '../design'
import { buildChains, dayKey, type LNode } from '../lineage'
import type { Record } from '../record'

const W = 240, H = 44, COL = 288, ROW = 56, CHAIN_GAP = 33

const RULE_WORD: { [k: string]: string } = {
  unsourced_action: 'no source', unfollowed_commitment: "didn't happen", disclosure: 'confidential',
}

interface Placed { node: LNode; x: number; y: number }

export function Day({ record }: { record: Record }) {
  const [params, setParams] = useSearchParams()
  const navigate = useNavigate()
  const [sel, setSel] = useState<string | null>(null)

  const days = [...new Set(record.trace.map((e) => dayKey(e.ts)))].sort().slice(-10)
  const last = days[days.length - 1]
  const day = days.includes(params.get('day') ?? '') ? params.get('day')! : last
  const goTo = (d: string | undefined) => { if (d) { setSel(null); setParams(d === last ? {} : { day: d }) } }

  // Esc clears the chosen box; the arrow keys step through the days.
  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => {
      if (ev.target instanceof HTMLInputElement) return
      const i = days.indexOf(day)
      if (ev.key === 'Escape') setSel(null)
      if (ev.key === 'ArrowLeft') goTo(days[i - 1])
      if (ev.key === 'ArrowRight') goTo(days[i + 1])
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  if (!day) return <p className="empty">Nothing recorded yet.</p>
  const flaggedDays = new Set(record.flags.filter((f) => f.status === 'open')
    .flatMap((f) => f.events.map((e) => dayKey(e.ts))))

  // Chains built from this day's events alone, in the order they started.
  const todays = record.trace.filter((e) => dayKey(e.ts) === day)
  const chains = buildChains(todays, record.links, record.flags, record.names)

  const placed: Placed[] = []
  const edges: { from: string; to: string; style: string; hot: boolean }[] = []
  const dividers: number[] = []
  let top = 0
  for (const c of chains) {
    if (top > 0) dividers.push(top - CHAIN_GAP / 2 - 6)
    for (const n of c.nodes) placed.push({ node: n, x: n.col * COL, y: top + n.row * ROW })
    edges.push(...c.edges)
    top += c.rows * ROW + CHAIN_GAP
  }
  const byId = new Map(placed.map((p) => [p.node.id, p]))
  const width = Math.max(...placed.map((p) => p.x + W), W)
  const height = Math.max(top - CHAIN_GAP, H)
  const flagged = placed.filter((p) => p.node.flag && p.node.kind === 'event').length

  // A chosen box keeps lit everything it is connected to, both ways along its chain.
  const lit = new Set<string>()
  if (sel) {
    const walk = (id: string, dir: 'from' | 'to') => {
      lit.add(id)
      for (const e of edges) {
        const [a, b] = dir === 'to' ? [e.from, e.to] : [e.to, e.from]
        if (a === id && !lit.has(b)) walk(b, dir)
      }
    }
    walk(sel, 'to'); lit.delete(sel); walk(sel, 'from')
  }
  const dim = (id: string) => sel !== null && !lit.has(id)
  const chosen = sel ? byId.get(sel)?.node.event : undefined

  const click = (n: LNode) => {
    if (n.flag) navigate(`/flags?flag=${n.flag.flag_id}`)
    else setSel(sel === n.id ? null : n.id)
  }

  return (
    <>
      <div className="page-head">
        <h1>{fmtDay(`${day}T12:00:00Z`)}</h1>
        <nav className="days" aria-label="Day">
          {days.map((d) => (
            <button key={d} type="button" className={d === day ? 'day day-on' : 'day'}
              onClick={() => goTo(d)}>
              {fmtDay(`${d}T12:00:00Z`).split(' ').slice(0, 2).join(' ')}
              {flaggedDays.has(d) && <span className="dot-flag" aria-label="flagged" />}
            </button>
          ))}
        </nav>
      </div>
      <p className={flagged ? 'verdict verdict-bad' : 'verdict'}>
        {todays.length} events in {chains.length} {chains.length === 1 ? 'chain' : 'chains'}
        {flagged ? ` · ${flagged} flagged, click one to see the rule` : ' · all clear'}
      </p>

      <div className="card dayg-card" onClick={(ev) => { if (!(ev.target as HTMLElement).closest('.dn')) setSel(null) }}>
        <div className="dayg" style={{ width, height }}>
          <svg width={width} height={height} aria-hidden>
            {dividers.map((y) => <line key={y} x1={0} x2={width} y1={y} y2={y} stroke="var(--divider)" />)}
            {edges.map((e) => {
              const a = byId.get(e.from), b = byId.get(e.to)
              if (!a || !b) return null
              const x1 = a.x + W, y1 = a.y + H / 2, x2 = b.x, y2 = b.y + H / 2, mx = (x1 + x2) / 2
              return (
                <path key={`${e.from}-${e.to}`} d={`M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`}
                  fill="none" stroke={e.hot ? 'var(--coral)' : 'var(--edge)'} strokeWidth={e.hot ? 2 : 1.3}
                  strokeDasharray={e.style === 'judged' ? '1 4' : e.style === 'missing' ? '4 4' : undefined}
                  strokeLinecap="round" opacity={dim(e.from) || dim(e.to) ? 0.15 : 1} />
              )
            })}
          </svg>
          {placed.map(({ node: n, x, y }) => (
            <button key={n.id} type="button"
              className={['dn', n.event?.is_input && 'dn-in', n.flag && 'dn-flag',
                n.kind !== 'event' && 'dn-missing', sel === n.id && 'dn-sel'].filter(Boolean).join(' ')}
              style={{ left: x, top: y, width: W, height: H, opacity: dim(n.id) ? 0.3 : 1 }}
              title={n.flag ? `${n.event?.summary ?? n.flag.summary} (click to open the flag)` : n.event?.summary ?? n.label}
              onClick={() => click(n)}>
              <span className="dn-label">{label(n)}</span>
              <span className="dn-sub">{sub(n)}</span>
            </button>
          ))}
        </div>
        {chosen ? (
          <p className="dayg-detail">
            <span className="mono muted">{fmtTime(chosen.ts)} · {chosen.agent_name}</span> {chosen.summary}
          </p>
        ) : (
          <p className="dayg-detail caption">Click a box to follow its chain · ← → change the day · Esc clears</p>
        )}
      </div>
    </>
  )
}

function label(n: LNode): string {
  const e = n.event
  if (!e?.is_input) return n.label
  const ref = e.payload.order_id ?? e.payload.ref
  return `From ${e.origin_name?.replace(/\s*\(.*\)/, '') ?? 'outside'}${ref ? ` · #${ref}` : ''}`
}

/** Second line: when, who, and the rule if one broke here. */
function sub(n: LNode): string {
  const rule = n.flag ? RULE_WORD[(n.flag as FlagRow).rule] : ''
  const e = n.event
  if (!e) return n.kind === 'no-input' ? 'nothing came before' : 'rule not applied'
  const who = e.is_input ? `→ ${e.agent_name}` : e.agent_name
  return [fmtTime(e.ts), who, rule].filter(Boolean).join(' · ')
}
