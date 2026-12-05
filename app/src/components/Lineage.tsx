// One chain, left to right from where it started. Edges taper from source to
// target (design system 10.2); flagged steps are coral. Click a step to see it.

import { useState } from 'react'
import type { LinkRow } from '../data'
import { fmtWhen, Glyph, RULES } from '../design'
import type { Chain, LNode } from '../lineage'

const W = 164      // node width
const H = 48       // node height
const COL = 216    // column pitch
const ROW = 64     // row pitch
const PAD = 12

const x = (n: LNode) => PAD + n.col * COL
const y = (n: LNode) => PAD + n.row * ROW

function taper(x1: number, y1: number, x2: number, y2: number, a: number, b: number) {
  const mx = (x1 + x2) / 2
  return `M${x1},${y1 - a} C${mx},${y1 - a} ${mx},${y2 - b} ${x2},${y2 - b}`
    + ` L${x2},${y2 + b} C${mx},${y2 + b} ${mx},${y1 + a} ${x1},${y1 + a} Z`
}

function curve(x1: number, y1: number, x2: number, y2: number) {
  const mx = (x1 + x2) / 2
  return `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`
}

export function Lineage({ chain, links }: { chain: Chain; links: LinkRow[] }) {
  const [openId, setOpenId] = useState<string | null>(null)
  const byId = new Map(chain.nodes.map((n) => [n.id, n]))
  const width = PAD * 2 + (chain.cols - 1) * COL + W
  const height = PAD * 2 + (chain.rows - 1) * ROW + H
  const open = openId ? byId.get(openId) : undefined

  return (
    <div className="lineage">
      <div className="lineage-map" style={{ width, height }}>
        <svg width={width} height={height} aria-hidden>
          <defs>
            <linearGradient id="warm" x1="0" x2="1" y1="0" y2="0">
              <stop offset="0" stopColor="var(--butter)" />
              <stop offset="0.5" stopColor="var(--tangerine)" />
              <stop offset="1" stopColor="var(--coral)" />
            </linearGradient>
            <linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">
              <stop offset="0" stopColor="var(--coral)" />
              <stop offset="1" stopColor="var(--ghost)" />
            </linearGradient>
          </defs>
          {chain.edges.map((e) => {
            const a = byId.get(e.from)
            const b = byId.get(e.to)
            if (!a || !b) return null
            const x1 = x(a) + W, y1 = y(a) + H / 2, x2 = x(b), y2 = y(b) + H / 2
            const key = `${e.from}-${e.to}`
            if (e.style === 'missing') {
              return <path key={key} d={curve(x1, y1, x2, y2)} fill="none" stroke="url(#fade)"
                strokeWidth={2.4} strokeDasharray="4 5" strokeLinecap="round" />
            }
            if (e.style === 'judged') {
              return <path key={key} d={curve(x1, y1, x2, y2)} fill="none"
                stroke={e.hot ? 'var(--coral)' : 'var(--edge)'} strokeWidth={1.8}
                strokeDasharray="0.1 5" strokeLinecap="round" />
            }
            return e.hot
              ? <path key={key} d={taper(x1, y1, x2, y2, 2.1, 1.3)} fill="url(#warm)" />
              : <path key={key} d={taper(x1, y1, x2, y2, 1.3, 0.65)} fill="var(--edge)" />
          })}
        </svg>
        {chain.nodes.map((n) => (
          <button
            key={n.id}
            type="button"
            className={nodeClass(n, n.id === openId)}
            style={{ left: x(n), top: y(n), width: W, height: H }}
            onClick={() => setOpenId(n.id === openId ? null : n.id)}
            aria-expanded={n.id === openId}
            aria-label={`${n.event?.summary ?? n.label}${n.flag ? '. Flagged' : ''}`}
            title={n.event?.summary ?? n.label}
          >
            <span className="node-sub">{n.sub}</span>
            <span className="node-label">{n.label}</span>
            {n.flag && (n.kind !== 'event' || isFocal(n)) && (
              <span className="node-badge"><Glyph name={RULES[n.flag.rule].glyph} size={18} /></span>
            )}
          </button>
        ))}
      </div>
      {open && <Detail node={open} links={links} />}
    </div>
  )
}

/** The badge goes on the box where the chain breaks, not on every flagged step. */
function isFocal(n: LNode) {
  const f = n.flag!
  if (f.rule === 'unsourced_action') return n.event?.action != null || n.event?.kind === 'money'
  if (f.rule === 'disclosure') return n.event?.event_id === f.events[f.events.length - 1].event_id
  return false
}

function nodeClass(n: LNode, open: boolean) {
  return [
    'node',
    n.event?.is_input && 'node-input',
    n.flag && 'node-flag',
    n.kind !== 'event' && `node-${n.kind}`,
    open && 'node-open',
  ].filter(Boolean).join(' ')
}

function Detail({ node, links }: { node: LNode; links: LinkRow[] }) {
  const e = node.event
  const f = node.flag
  const mine = e ? links.filter((l) => l.status !== 'dismissed' && (l.from_event === e.event_id || l.to_event === e.event_id)) : []
  const breaks = mine.filter((l) => l.kind === 'breaks' && l.from_event === e?.event_id)
  const other = mine.filter((l) => !breaks.includes(l))

  return (
    <div className="detail">
      {e ? (
        <>
          <p className="detail-title">{e.summary}</p>
          <p className="caption">
            {fmtWhen(e.ts)} · {e.is_input ? e.origin_name : e.agent_name}
            <span className="mono"> · #{e.seq} · {e.kind}{e.action ? ` · ${e.action}` : ''}</span>
          </p>
        </>
      ) : (
        <p className="detail-title">{node.label}</p>
      )}

      {f && (
        <div className="detail-flag">
          <span className="chip chip-flag"><Glyph name={RULES[f.rule].glyph} size={18} />{RULES[f.rule].label}</span>
          <span className="mono muted">{f.rule}</span>
          <p>{f.summary}</p>
          <p className="muted">{RULES[f.rule].why}</p>
        </div>
      )}

      {breaks.map((l) => (
        <div key={l.link_id} className="detail-flag">
          <span className="chip chip-flag">Breaks a rule</span>
          {l.basis === 'judged' && <span className="tag-judged">judged</span>}
          <p>{l.to_agent_name}: {l.to_summary}</p>
          {l.rationale && <p className="muted">{l.rationale}</p>}
        </div>
      ))}

      {other.length > 0 && (
        <ul className="detail-links">
          {other.map((l) => {
            const out = l.from_event === e!.event_id
            return (
              <li key={l.link_id}>
                <span className="mono muted">{out ? `${l.kind} →` : `← ${l.kind}`}</span>{' '}
                {out ? l.to_summary : l.from_summary}
                {l.basis === 'judged' && <> <span className="tag-judged">{l.status === 'suggested' ? 'judged · suggested' : 'judged'}</span></>}
                {l.rationale && <span className="muted"> {l.rationale}</span>}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
