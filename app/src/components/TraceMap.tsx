// The trace (design system section 10): inputs → who did it → what they did,
// drawn as SVG with tapered S-curve edges, thick at the source and thin at the target.

import { useId } from 'react'

export type NodeState =
  | 'normal' | 'input' | 'system' | 'commitment' | 'flagged' | 'confidential'
  | 'seed' // no-source: a dotted ring where the input should be
  | 'ghost' // didn't-happen: what should have followed

export interface MapNode {
  id: string
  col: 0 | 1 | 2 | 3
  sub: string
  label: string
  state: NodeState
}

export interface MapEdge {
  from: string
  to: string
  hot?: boolean
  dashed?: boolean // commitment, nothing followed
}

const COLS = [
  { x: 0, w: 260 },
  { x: 320, w: 170 },
  { x: 550, w: 320 },
  { x: 930, w: 220 },
]
const NODE_H = 56
const PITCH = 76
const TOP = 36
const HEADS = ['Inputs · where they came from', 'Who did it', 'What they did', 'What should have followed']

function taperPath(x0: number, y0: number, x1: number, y1: number, w0: number, w1: number): string {
  const dx = (x1 - x0) / 2
  const c1x = x0 + dx, c1y = y0, c2x = x1 - dx, c2y = y1
  const N = 24
  const left: string[] = []
  const right: string[] = []
  for (let i = 0; i <= N; i++) {
    const t = i / N
    const mt = 1 - t
    const x = mt ** 3 * x0 + 3 * mt ** 2 * t * c1x + 3 * mt * t ** 2 * c2x + t ** 3 * x1
    const y = mt ** 3 * y0 + 3 * mt ** 2 * t * c1y + 3 * mt * t ** 2 * c2y + t ** 3 * y1
    const tx = 3 * mt ** 2 * (c1x - x0) + 6 * mt * t * (c2x - c1x) + 3 * t ** 2 * (x1 - c2x)
    const ty = 3 * mt ** 2 * (c1y - y0) + 6 * mt * t * (c2y - c1y) + 3 * t ** 2 * (y1 - c2y)
    const len = Math.hypot(tx, ty) || 1
    const nx = -ty / len, ny = tx / len
    const hw = (w0 + (w1 - w0) * t) / 2
    left.push(`${(x + nx * hw).toFixed(1)} ${(y + ny * hw).toFixed(1)}`)
    right.push(`${(x - nx * hw).toFixed(1)} ${(y - ny * hw).toFixed(1)}`)
  }
  return `M${left.join(' L')} L${right.reverse().join(' L')} Z`
}

function clip(s: string, width: number, px: number): string {
  const max = Math.floor((width - 32) / px)
  return s.length > max ? s.slice(0, max - 1) + '…' : s
}

export function TraceMap({ nodes, edges, label }: { nodes: MapNode[]; edges: MapEdge[]; label: string }) {
  const gid = useId().replace(/:/g, '')
  const usedCols = [0, 1, 2, 3].filter((c) => nodes.some((n) => n.col === c))
  const lastCol = Math.max(2, ...usedCols)
  const width = COLS[lastCol].x + COLS[lastCol].w + 4
  const counts = [0, 1, 2, 3].map((c) => nodes.filter((n) => n.col === c).length)
  const tallest = Math.max(...counts, 1)
  const height = TOP + tallest * PITCH + 8

  const pos = new Map<string, { x: number; y: number; w: number }>()
  for (const c of [0, 1, 2, 3]) {
    const inCol = nodes.filter((n) => n.col === c)
    const offset = ((tallest - inCol.length) * PITCH) / 2
    inCol.forEach((n, i) => pos.set(n.id, { x: COLS[c].x, y: TOP + offset + i * PITCH, w: COLS[c].w }))
  }

  return (
    <svg className="trace-map" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}
      style={{ minWidth: Math.min(width, 720) }}>
      <defs>
        <linearGradient id={`${gid}-hot`} x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor="var(--butter)" />
          <stop offset="0.5" stopColor="var(--tangerine)" />
          <stop offset="1" stopColor="var(--coral)" />
        </linearGradient>
        <linearGradient id={`${gid}-fade`} x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor="var(--coral)" />
          <stop offset="1" stopColor="var(--ghost)" />
        </linearGradient>
      </defs>

      {[0, 1, 2, 3].filter((c) => c <= lastCol && counts[c] > 0).map((c) => (
        <text key={c} className="colhead" x={COLS[c].x} y={14}>{HEADS[c]}</text>
      ))}

      {edges.map((e, i) => {
        const a = pos.get(e.from), b = pos.get(e.to)
        if (!a || !b) return null
        const x0 = a.x + a.w, y0 = a.y + NODE_H / 2, x1 = b.x, y1 = b.y + NODE_H / 2
        if (e.dashed) {
          return (
            <path key={i} d={`M${x0} ${y0} C${(x0 + x1) / 2} ${y0} ${(x0 + x1) / 2} ${y1} ${x1} ${y1}`}
              fill="none" stroke={`url(#${gid}-fade)`} strokeWidth={1.4} strokeDasharray="3 5" strokeLinecap="round" />
          )
        }
        const [w0, w1] = e.hot ? [4.2, 2.6] : [2.6, 1.3]
        return (
          <path key={i} d={taperPath(x0, y0, x1, y1, w0, w1)}
            fill={e.hot ? `url(#${gid}-hot)` : 'var(--edge)'} />
        )
      })}

      {nodes.map((n) => {
        const p = pos.get(n.id)!
        return <Node key={n.id} node={n} x={p.x} y={p.y} w={p.w} />
      })}
    </svg>
  )
}

function Node({ node, x, y, w }: { node: MapNode; x: number; y: number; w: number }) {
  if (node.state === 'seed') {
    const cx = x + w - 14, cy = y + NODE_H / 2
    const dots = Array.from({ length: 10 }, (_, i) => {
      const a = (i / 10) * Math.PI * 2
      return <circle key={i} cx={cx + 9 * Math.cos(a)} cy={cy + 9 * Math.sin(a)} r={0.9} fill="var(--flag)" />
    })
    return (
      <g aria-hidden="true">
        {dots}
        <text className="seed-label" x={x + w - 32} y={cy + 4} textAnchor="end">no input found</text>
      </g>
    )
  }
  if (node.state === 'ghost') {
    const cx = x + 14, cy = y + NODE_H / 2
    return (
      <g>
        <circle cx={cx} cy={cy} r={12} fill="none" stroke="var(--ghost)" strokeWidth={1.4}
          strokeDasharray="0.1 4.5" strokeLinecap="round" aria-hidden="true" />
        <text className="label" x={cx + 22} y={cy - 2} style={{ fill: 'var(--text-muted)', fontWeight: 400 }}>
          {clip(node.label, w, 7)}
        </text>
        <text className="ghost-label" x={cx + 22} y={cy + 14}>{node.sub}</text>
      </g>
    )
  }

  const style = {
    normal: { fill: 'var(--surface)', stroke: 'var(--line-strong)', sw: 1 },
    input: { fill: 'var(--cream)', stroke: 'var(--ink)', sw: 1.2 },
    system: { fill: 'var(--cream)', stroke: 'var(--ink)', sw: 1.2 },
    commitment: { fill: 'var(--surface)', stroke: 'var(--line-strong)', sw: 1 },
    flagged: { fill: 'var(--flag-bg)', stroke: 'var(--flag)', sw: 2 },
    confidential: { fill: 'var(--conf-bg)', stroke: 'var(--conf)', sw: 1.6 },
  }[node.state]

  return (
    <g>
      <rect x={x} y={y} width={w} height={NODE_H} rx={12} fill={style.fill} stroke={style.stroke} strokeWidth={style.sw} />
      {node.state === 'system' && (
        <line x1={x + 8} x2={x + w - 8} y1={y + NODE_H - 8} y2={y + NODE_H - 8} stroke="var(--ink)" strokeWidth={1} />
      )}
      <text className="sub" x={x + 16} y={y + 22}>{clip(node.sub, w, 6.6)}</text>
      <text className="label" x={x + 16} y={y + 41}>{clip(node.label, w, 7.6)}</text>
      {node.state === 'commitment' && (
        <circle cx={x + w - 12} cy={y + 12} r={5} fill="none" stroke="var(--ink)" strokeWidth={1.2} />
      )}
      {node.state === 'flagged' && (
        <g aria-hidden="true">
          <circle cx={x + w - 12} cy={y + 12} r={7} fill="var(--surface)" stroke="var(--flag)" strokeWidth={1.5} />
          <path d={`M${x + w - 15} ${y + 9} L${x + w - 9} ${y + 15} M${x + w - 9} ${y + 9} L${x + w - 15} ${y + 15}`}
            stroke="var(--flag)" strokeWidth={1.5} strokeLinecap="round" />
        </g>
      )}
    </g>
  )
}
