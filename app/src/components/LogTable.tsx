import type { ChainStatus, FlagRow, TraceRow } from '../data'
import { Glyph, RULES, fmtWhen, shortHash } from '../design'

/** The record, cut for checking (design system 9.6 and 12.4). */
export function LogTable({ rows, flags, showHashes = true }: {
  rows: TraceRow[]
  flags: FlagRow[]
  showHashes?: boolean
}) {
  const ruleOf = new Map<string, FlagRow['rule']>()
  for (const f of flags) for (const e of f.events) if (!ruleOf.has(e.event_id)) ruleOf.set(e.event_id, f.rule)

  return (
    <div className="log-wrap">
      <table className="log">
        <thead>
          <tr>
            <th>#</th><th>time</th><th>by</th><th>kind</th><th>what happened</th><th>rule</th>
            {showHashes && <><th>prev</th><th>hash</th></>}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const rule = ruleOf.get(r.event_id)
            return (
              <tr key={r.event_id} className={r.is_flagged ? 'flagged' : undefined}>
                <td>{r.seq}</td>
                <td style={{ whiteSpace: 'nowrap' }}>{fmtWhen(r.ts)}</td>
                <td>{r.is_input ? `${r.origin_name ?? '?'} → ${r.agent_name}` : r.agent_name}</td>
                <td>{r.is_input ? `input.${r.entry_point}` : `${r.kind}${r.action ? `.${r.action}` : ''}`}</td>
                <td className="what">{r.summary}</td>
                <td className="rule">
                  {rule && (
                    <span style={{ display: 'inline-flex', gap: 4, alignItems: 'center' }}>
                      {rule} <Glyph name={RULES[rule].glyph} size={16} />
                    </span>
                  )}
                </td>
                {showHashes && <><td className="muted">{shortHash(r.prev_hash)} →</td><td>{shortHash(r.hash)}</td></>}
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export function ChainFooter({ chain }: { chain: ChainStatus | undefined }) {
  if (!chain) return null
  const intact = chain.ok && chain.heads_ok
  return (
    <div className={`chain-footer mono${intact ? '' : ' bad'}`}>
      <Glyph name={intact ? 'verdicts/clear' : 'verdicts/broke-a-rule'} size={20} />
      {intact
        ? `chain intact · ${chain.events_checked.toLocaleString('en-GB')} events · append only`
        : !chain.ok
          ? `chain broken at #${chain.first_bad_seq}`
          : 'chain re-written after flags were raised (pinned heads missing)'}
    </div>
  )
}
