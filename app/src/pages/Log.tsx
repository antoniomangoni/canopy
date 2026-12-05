import { useState } from 'react'
import { Link } from 'react-router-dom'
import type { FlagRow } from '../data'
import { fmtWhen, shortHash } from '../design'
import { dayKey } from '../lineage'
import type { Record } from '../record'

export function Log({ record }: { record: Record }) {
  const [onlyFlagged, setOnlyFlagged] = useState(false)
  const flagOf = new Map<string, FlagRow>(record.flags.flatMap((f) => f.events.map((e) => [e.event_id, f] as const)))
  const rows = onlyFlagged ? record.trace.filter((e) => e.is_flagged) : record.trace
  const c = record.chain

  return (
    <>
      <div className="page-head"><h1>Log</h1></div>
      <div className="verdict log-bar">
        <span>The event log as stored: append only, each row chained to the one before</span>
        <label className="toggle">
          <input type="checkbox" checked={onlyFlagged} onChange={(e) => setOnlyFlagged(e.target.checked)} />
          Flagged only
        </label>
      </div>
      <div className="card table-wrap">
        <table className="log">
          <thead>
            <tr><th>#</th><th>When</th><th>By</th><th>Kind</th><th>Action</th><th>What happened</th><th>Flag</th><th>Hash</th></tr>
          </thead>
          <tbody>
            {rows.map((e) => (
              <tr key={e.event_id} className={e.is_flagged ? 'row-flag' : ''}>
                <td className="mono">{e.seq}</td>
                <td className="mono"><Link className="link-quiet" to={`/?day=${dayKey(e.ts)}`} title="See this day">{fmtWhen(e.ts)}</Link></td>
                <td>{e.is_input ? `${e.origin_name} → ${e.agent_name}` : e.agent_name}</td>
                <td className="mono">{e.kind}</td>
                <td className="mono">{e.action ?? ''}</td>
                <td>{e.summary}</td>
                <td className="mono flag-cell">
                  {flagOf.has(e.event_id) && <Link to={`/flags?flag=${flagOf.get(e.event_id)!.flag_id}`}>{flagOf.get(e.event_id)!.rule}</Link>}
                </td>
                <td className="mono muted" title={e.hash}>{shortHash(e.prev_hash)}→{shortHash(e.hash)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {c && (
          <p className="log-foot mono">
            {c.ok && c.heads_ok ? 'chain intact' : `chain broken${c.first_bad_seq ? ` at #${c.first_bad_seq}` : ''}`}
            {' · '}{c.events_checked} events · head {c.head_hash}
          </p>
        )}
      </div>
    </>
  )
}
