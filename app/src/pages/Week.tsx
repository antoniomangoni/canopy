// The week: what each agent did, day by day, and how the flags built up over it.
// History is the grid (lanes × days); inference is the threads below it, one per
// flag, drawn across the same days so a pattern spread over several days (three
// late arrivals, then nothing) can be seen at once. Not in DESIGN_SYSTEM.md yet:
// a Proposed screen, built from its tokens, chips and trace rules.

import { useState } from 'react'
import { Link } from 'react-router-dom'
import { getFlags, getLinks, getTrace, type FlagRow, type LinkRow, type TraceRow } from '../data'
import { FlagChip } from '../components/Flags'
import { asTitle, fmtTime } from '../design'
import { useData } from '../useData'
import { CantReach } from './Home'

const DAY_MS = 86_400_000
const MAX_DAYS = 10 // the record's span shown at once; longer records page by 7 days
const PER_CELL = 4

const dayHead = new Intl.DateTimeFormat('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
const dayShort = new Intl.DateTimeFormat('en-GB', { weekday: 'short' })

function startOfDay(ts: string | Date): Date {
  const d = new Date(ts)
  d.setHours(0, 0, 0, 0)
  return d
}
const dayIndex = (ts: string, first: Date) => Math.round((startOfDay(ts).getTime() - first.getTime()) / DAY_MS)
const dayFrac = (ts: string) => { const d = new Date(ts); return (d.getHours() * 60 + d.getMinutes()) / 1440 }
const amountOf = (t: TraceRow) => Number(t.payload.amount_eur ?? t.payload.amount ?? NaN)
const euro = (n: number) => `€${n.toLocaleString('en-GB', { maximumFractionDigits: 2 })}`
const shortName = (s: string | null) => (s ?? 'Someone').replace(/\s*\(.*\)\s*$/, '')
const ordinal = (n: number) => `${n}${['th', 'st', 'nd', 'rd'][n % 100 > 10 && n % 100 < 14 ? 0 : n % 10] ?? 'th'}`

export function Week() {
  const { data, error, reload } = useData(async () => {
    const [trace, flags, links] = await Promise.all([getTrace(), getFlags(), getLinks()])
    return { trace, flags, links }
  })
  const [page, setPage] = useState<number | null>(null)

  if (error) return <CantReach onRetry={reload} />
  if (!data) return <p className="muted">Loading the week…</p>
  const { trace, flags, links } = data
  if (trace.length === 0) return <p className="body-sm">Nothing on record yet.</p>

  // Days from the first event to the last; page by 7 when the record is longer.
  const firstDay = startOfDay(trace[0].ts)
  const span = dayIndex(trace[trace.length - 1].ts, firstDay) + 1
  const pages = span <= MAX_DAYS ? 1 : Math.ceil(span / 7)
  const current = page ?? pages - 1
  const offset = pages === 1 ? 0 : current * 7
  const n = pages === 1 ? span : 7
  const first = new Date(firstDay.getFullYear(), firstDay.getMonth(), firstDay.getDate() + offset)
  const days = Array.from({ length: n }, (_, i) => new Date(first.getFullYear(), first.getMonth(), first.getDate() + i))
  const inWindow = trace.filter((t) => { const i = dayIndex(t.ts, first); return i >= 0 && i < n })

  const lanes: { id: string; label: string; sub: string; rows: TraceRow[] }[] = [
    { id: 'outside', label: 'From outside', sub: 'inputs', rows: inWindow.filter((t) => t.is_input) },
    ...[...new Map(inWindow.filter((t) => !t.is_input).map((t) => [t.agent_id, t.agent_name]))].map(([id, name]) => ({
      id, label: name, sub: 'did', rows: inWindow.filter((t) => !t.is_input && t.agent_id === id && t.kind !== 'reasoning'),
    })),
  ]
  const spendByDay = days.map((_, i) => inWindow
    .filter((t) => t.kind === 'money' && dayIndex(t.ts, first) === i && !Number.isNaN(amountOf(t)))
    .reduce((sum, t) => sum + amountOf(t), 0))
  const totalSpend = spendByDay.reduce((a, b) => a + b, 0)
  const flagsHere = flags.filter((f) => f.events.some((e) => { const i = dayIndex(e.ts, first); return i >= 0 && i < n }))
  const flaggedDays = new Set(flagsHere.flatMap((f) => f.events.map((e) => dayIndex(e.ts, first))))

  const cols = `160px repeat(${n}, minmax(0, 1fr))`

  return (
    <>
      <div className="card summary-strip">
        <span className="lead">The week</span>
        <span className="body-sm muted">
          {dayHead.format(days[0])} – {dayHead.format(days[n - 1])} · {inWindow.length} events
          {totalSpend > 0 && ` · ${euro(totalSpend)} paid out`}
        </span>
        <span className="chips">
          {pages > 1 && (
            <>
              <button className="btn btn-secondary btn-small" disabled={current === 0} onClick={() => setPage(current - 1)}>← Earlier</button>
              <button className="btn btn-secondary btn-small" disabled={current === pages - 1} onClick={() => setPage(current + 1)}>Later →</button>
            </>
          )}
        </span>
      </div>

      <section className="card" style={{ padding: 0 }}>
        <div className="wk-scroll">
          <div className="wk-grid" style={{ gridTemplateColumns: cols, ['--days' as string]: n }}>
            <div className="wk-corner overline">History</div>
            {days.map((d, i) => (
              <div key={i} className="wk-day-head">
                <span className="title" style={{ fontSize: 14, lineHeight: '20px' }}>{dayHead.format(d)}</span>
                {flaggedDays.has(i) && <span className="wk-flag-dot" title="A flagged event happened this day" />}
              </div>
            ))}

            {lanes.map((lane) => (
              <Lane key={lane.id} lane={lane} days={n} first={first} />
            ))}

            <div className="wk-lane"><span>Paid out</span><span className="mono muted">money</span></div>
            {spendByDay.map((s, i) => (
              <div key={i} className="wk-cell wk-spend mono">{s > 0 ? euro(s) : <span className="muted">–</span>}</div>
            ))}
          </div>
        </div>
      </section>

      <section className="card section" style={{ padding: 0 }}>
        <div style={{ padding: 'var(--space-6) var(--space-6) 0' }}>
          <h2 className="overline">What built up</h2>
          <p className="body-sm muted" style={{ marginBottom: 'var(--space-2)' }}>
            Each flag, drawn across the days its events happened on.
          </p>
        </div>
        <div className="wk-scroll">
          <div className="wk-grid" style={{ gridTemplateColumns: cols, ['--days' as string]: n }}>
            {flagsHere.length === 0 && (
              <div className="body-sm" style={{ gridColumn: '1 / -1', padding: 'var(--space-6)' }}>Nothing built up this week.</div>
            )}
            {flagsHere.map((f) => (
              <Thread key={f.flag_id} flag={f} trace={trace} links={links} first={first} n={n} />
            ))}
          </div>
        </div>
      </section>
    </>
  )
}

function Lane({ lane, days, first }: {
  lane: { id: string; label: string; sub: string; rows: TraceRow[] }
  days: number
  first: Date
}) {
  return (
    <>
      <div className="wk-lane"><span>{lane.label}</span><span className="mono muted">{lane.sub}</span></div>
      {Array.from({ length: days }, (_, i) => {
        const rows = lane.rows.filter((t) => dayIndex(t.ts, first) === i)
        return (
          <div key={i} className="wk-cell">
            {rows.slice(0, PER_CELL).map((t) => (
              <div key={t.event_id} className={`wk-item${t.is_flagged ? ' flagged' : ''}`} title={`#${t.seq} · ${t.summary}`}>
                <span className="t">{fmtTime(t.ts)}{t.is_input ? ` · ${shortName(t.origin_name)}` : ''}</span>
                <span className="s">{t.summary}</span>
              </div>
            ))}
            {rows.length > PER_CELL && <Link to="/log" className="caption">+{rows.length - PER_CELL} more</Link>}
          </div>
        )
      })}
    </>
  )
}

interface Step {
  t: TraceRow
  x: number
  label: string
  kind: 'in' | 'commit' | 'hot' | 'plain'
  judged?: LinkRow
}

function Thread({ flag, trace, links, first, n }: {
  flag: FlagRow
  trace: TraceRow[]
  links: LinkRow[]
  first: Date
  n: number
}) {
  const byId = new Map(trace.map((t) => [t.event_id, t]))
  const rows = flag.events.map((e) => byId.get(e.event_id)).filter((t): t is TraceRow => !!t).sort((a, b) => a.seq - b.seq)
  const ids = new Set(rows.map((r) => r.event_id))
  const triggers = new Map(links.filter((l) => l.kind === 'triggers' && ids.has(l.from_event)).map((l) => [l.from_event, l]))
  const xOf = (t: TraceRow) => Math.min(99, Math.max(1, ((dayIndex(t.ts, first) + dayFrac(t.ts)) / n) * 100))
  const day = 100 / n

  let inputCount = 0
  const steps: Step[] = rows.map((t) => {
    let label: string
    let kind: Step['kind'] = 'plain'
    if (t.is_input) {
      inputCount += 1
      label = flag.rule === 'unfollowed_commitment' ? `${shortName(t.origin_name)} · ${ordinal(inputCount)}` : shortName(t.origin_name)
      kind = 'in'
    } else if (t.is_commitment || t.kind === 'note') {
      label = 'rule set'
      kind = 'commit'
    } else if (t.kind === 'reasoning') {
      label = 'reasoning'
    } else {
      const amt = amountOf(t)
      label = Number.isNaN(amt) ? (t.action ?? t.kind).replace(/_/g, ' ') : euro(amt)
      kind = 'hot'
    }
    return { t, x: xOf(t), label, kind, judged: triggers.get(t.event_id) }
  })
  const x0 = steps[0]?.x ?? 0
  const x1 = steps[steps.length - 1]?.x ?? 0
  const ghost = flag.rule === 'unfollowed_commitment' ? Math.min(x1 + day * 0.8, 99) : null
  const seed = flag.rule === 'unsourced_action' && !rows.some((r) => r.is_input) ? Math.max(x0 - day * 0.6, 1) : null

  return (
    <>
      <div className="wk-thread-head" style={{ gridColumn: '1 / -1' }}>
        <FlagChip rule={flag.rule} />
        <Link to={`/flags/${flag.flag_id}`} className="title" style={{ fontSize: 16, textDecoration: 'none' }}>
          {asTitle(flag.summary)}
        </Link>
        {flag.status !== 'open' && <span className="caption">{flag.status === 'reviewed' ? 'marked fine' : 'dismissed'}</span>}
      </div>
      <div className="wk-lane" style={{ alignSelf: 'center' }}>
        <span>{flag.agent_names.join(', ')}</span>
        <span className="mono muted">{flag.event_count} events</span>
      </div>
      <div className="thread-track" style={{ gridColumn: '2 / -1' }} aria-hidden="true">
        {seed !== null && (
          <>
            <span className="t-seed-line" style={{ left: `${seed}%`, width: `${x0 - seed}%` }} />
            <span className="t-seed" style={{ left: `${seed}%` }}><span className="t-label seed">no input found</span></span>
          </>
        )}
        <span className="t-line" style={{ left: `${x0}%`, width: `${x1 - x0}%` }} />
        {ghost !== null && (
          <>
            <span className="t-fade" style={{ left: `${x1}%`, width: `${ghost - x1}%` }} />
            <span className="t-ghost" style={{ left: `${ghost}%` }}><span className="t-label">nothing followed</span></span>
          </>
        )}
        {steps.map((s, i) => {
          const up = i > 0 && s.x - steps[i - 1].x < day * 0.35 && !(steps[i - 1] as Step & { up?: boolean }).up
          ;(s as Step & { up?: boolean }).up = up
          return (
            <span key={s.t.event_id} className={`t-dot ${s.kind}${s.judged ? ' judged' : ''}`} style={{ left: `${s.x}%` }}>
              <span className={`t-label${up ? ' up' : ''}`}>{s.label}</span>
            </span>
          )
        })}
      </div>
      <ol className="wk-steps" style={{ gridColumn: '2 / -1' }}>
        {steps.map((s) => (
          <li key={s.t.event_id}>
            <span className="mono muted">{dayShort.format(new Date(s.t.ts))} {fmtTime(s.t.ts)}</span>{' '}
            <span>{s.t.summary}</span>
            {s.judged && (
              <span className="wk-judged">
                {' '}<span className="tag tag-judged">judged</span>{' '}
                <span className={s.judged.status === 'suggested' ? 'claim' : undefined}>{s.judged.rationale}</span>
              </span>
            )}
          </li>
        ))}
        {ghost !== null && <li><span className="mono muted">after</span> <span className="muted">Nothing followed: no warning or message about it on record.</span></li>}
      </ol>
    </>
  )
}
