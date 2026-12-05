// Owner home, "Today at the café" (design system 12.1).

import { Link } from 'react-router-dom'
import { businessName, getChainStatus, getFlags, getGraph, getTrace, review, type FlagRow } from '../data'
import { FlagCard, FlagChip } from '../components/Flags'
import { TraceMap } from '../components/TraceMap'
import { ChainFooter, LogTable } from '../components/LogTable'
import { Glyph, RULES } from '../design'
import { homeMap } from '../maps'
import { useData } from '../useData'
import { OWNER } from '../owner'

async function load() {
  const [trace, flags, graph, chain] = await Promise.all([getTrace(), getFlags(), getGraph(), getChainStatus()])
  return { trace, flags, graph, chain }
}

export function Home() {
  const { data, error, reload } = useData(load)

  if (error) return <CantReach onRetry={reload} />
  if (!data) return <p className="muted">Loading the record…</p>

  const { trace, flags, graph, chain } = data
  const open = flags.filter((f) => f.status === 'open')
  const clear = trace.length - trace.filter((t) => t.is_flagged).length
  const byRule = new Map<FlagRow['rule'], number>()
  for (const f of open) byRule.set(f.rule, (byRule.get(f.rule) ?? 0) + 1)
  const map = homeMap(trace, graph.nodes)

  const fine = async (flag: FlagRow) => {
    await review({ targetKind: 'flag', targetId: flag.flag_id, decision: 'reviewed', reviewer: OWNER })
    reload()
  }

  return (
    <>
      <div className="card summary-strip">
        <span className="lead">This week at {businessName}</span>
        <span className="body-sm muted">
          {trace.length.toLocaleString('en-GB')} events · {clear.toLocaleString('en-GB')} clear
        </span>
        <span className="chips">
          {[...byRule].map(([rule, n]) => <FlagChip key={rule} rule={rule} count={n} />)}
        </span>
      </div>

      <div className="grid-home">
        <section className="card">
          <h2 className="overline">The café map</h2>
          <div className="map-scroll">
            <TraceMap nodes={map.nodes} edges={map.edges} label="Every input, who acted on it, and what they did" />
          </div>
        </section>

        <section>
          <h2 className="overline">Needs you</h2>
          {open.length === 0 ? (
            <div className="card empty">
              <Glyph name="verdicts/clear" size={24} />
              <div>
                <p className="title">Nothing needs you.</p>
                <p className="body-sm muted">{trace.length.toLocaleString('en-GB')} events, all traced.</p>
              </div>
            </div>
          ) : (
            <div className="stack">
              {open.map((f) => <FlagCard key={f.flag_id} flag={f} onFine={fine} />)}
            </div>
          )}
        </section>
      </div>

      <section className="card section" style={{ padding: 0 }}>
        <div style={{ padding: 'var(--space-6) var(--space-6) 0', display: 'flex', alignItems: 'baseline', gap: 'var(--space-4)' }}>
          <h2 className="overline">The record · last 4 events</h2>
          <Link to="/log" className="body-sm" style={{ marginLeft: 'auto' }}>See the whole log →</Link>
        </div>
        <LogTable rows={trace.slice(-4)} flags={flags} showHashes={false} />
        <ChainFooter chain={chain} />
      </section>
    </>
  )
}

export function CantReach({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="card stack" style={{ maxWidth: 560 }}>
      <p className="title">We can't reach your record right now.</p>
      <p className="body-sm">Nothing has been lost. We'll keep trying.</p>
      <div><button className="btn btn-secondary" onClick={onRetry}>Try again</button></div>
    </div>
  )
}

export { RULES }
