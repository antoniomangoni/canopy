import { Link } from 'react-router-dom'
import type { FlagRow } from '../data'
import { Glyph, RULES, asTitle, fmtWhen } from '../design'

export function FlagChip({ rule, count }: { rule: FlagRow['rule']; count?: number }) {
  const r = RULES[rule]
  return (
    <span className="chip chip-flag">
      <Glyph name={r.glyph} size={18} />
      {count !== undefined ? `${count} ${r.label.toLowerCase()}` : r.label}
    </span>
  )
}

export function ConfidentialChip() {
  return (
    <span className="chip chip-conf">
      <Glyph name="flags/confidential-tag-light" size={18} />
      Confidential
    </span>
  )
}

/** The owner's main object (design system 9.4). */
export function FlagCard({ flag, onFine }: { flag: FlagRow; onFine?: (flag: FlagRow) => void }) {
  const done = flag.status !== 'open'
  return (
    <article className={`card flag-card${done ? ' done' : ''}`}>
      <div className="top">
        <FlagChip rule={flag.rule} />
        {flag.rule === 'disclosure' && <ConfidentialChip />}
        <span className="caption meta">{fmtWhen(flag.last_ts)} · {flag.agent_names.join(', ')}</span>
      </div>
      <h3 className="title">{asTitle(flag.summary)}</h3>
      <p className="body-sm">{RULES[flag.rule].why}</p>
      <div className="actions">
        <Link className="btn btn-primary" to={`/flags/${flag.flag_id}`}>
          <Glyph name="icons/zoom" size={20} /> See the trace
        </Link>
        {done ? (
          <span className="caption">
            {flag.status === 'reviewed' ? 'Marked fine' : 'Dismissed'}
            {flag.last_review ? ` by ${flag.last_review.reviewer}` : ''}
          </span>
        ) : onFine && (
          <button className="btn btn-secondary" onClick={() => onFine(flag)}>
            <Glyph name="icons/tick" size={20} /> This was fine
          </button>
        )}
      </div>
    </article>
  )
}
