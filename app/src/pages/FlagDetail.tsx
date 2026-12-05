// Trace detail for one flag (design system 12.2): the focused path on the left,
// what happened and why on the right, then the links around it with their basis.

import { Link, useParams } from 'react-router-dom'
import { getFlag, getGraph, getLinks, getTrace, review, type LinkRow } from '../data'
import { ConfidentialChip, FlagChip } from '../components/Flags'
import { TraceMap } from '../components/TraceMap'
import { Glyph, RULES, asTitle, fmtTime, fmtWhen } from '../design'
import { flagMap } from '../maps'
import { useData } from '../useData'
import { OWNER } from '../owner'
import { CantReach } from './Home'

export function FlagDetail() {
  const { flagId = '' } = useParams()
  const { data, error, reload } = useData(async () => {
    const [flag, trace, graph, links] = await Promise.all([getFlag(flagId), getTrace(), getGraph(), getLinks()])
    return { flag, trace, graph, links }
  }, [flagId])

  if (error) return <CantReach onRetry={reload} />
  if (!data) return <p className="muted">Loading the trace…</p>
  const { flag, trace, graph, links } = data
  if (!flag) return <p>That flag isn't on record. <Link to="/">Back to today</Link></p>

  const rule = RULES[flag.rule]
  const ids = new Set(flag.events.map((e) => e.event_id))
  const around = links.filter((l) => ids.has(l.from_event) || ids.has(l.to_event))
  const map = flagMap(flag, trace, graph.nodes)
  const open = flag.status === 'open'

  const decide = async (target: 'flag' | 'link', id: string, decision: 'reviewed' | 'confirmed' | 'dismissed') => {
    let reason: string | undefined
    if (decision === 'dismissed') {
      reason = window.prompt('Why dismiss it? (kept on the record)') ?? undefined
      if (!reason?.trim()) return
    }
    try {
      await review({ targetKind: target, targetId: id, decision, reason, reviewer: OWNER })
      reload()
    } catch (e) {
      window.alert(e instanceof Error ? e.message : String(e))
    }
  }

  return (
    <>
      <nav className="crumb" aria-label="Breadcrumb">
        <Link to="/">Today</Link><span className="muted">›</span>
        <span className="body-sm">{asTitle(flag.summary)}</span>
      </nav>

      <div className="detail-head">
        <div className="stack" style={{ gap: 'var(--space-3)' }}>
          <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center', flexWrap: 'wrap' }}>
            <FlagChip rule={flag.rule} />
            {flag.rule === 'disclosure' && <ConfidentialChip />}
            <span className="caption">{fmtWhen(flag.last_ts)} · {flag.agent_names.join(', ')}</span>
          </div>
          <h1 className="h3">{asTitle(flag.summary)}</h1>
        </div>
        <div className="actions">
          {open ? (
            <button className="btn btn-secondary" onClick={() => decide('flag', flag.flag_id, 'reviewed')}>
              <Glyph name="icons/tick" size={20} /> This was fine
            </button>
          ) : (
            <span className="caption">
              {flag.status === 'reviewed' ? 'Marked fine' : 'Dismissed'}
              {flag.last_review && ` by ${flag.last_review.reviewer}, ${fmtWhen(flag.last_review.created_at)}`}
            </span>
          )}
          <button className="btn btn-secondary" disabled title="This can't be undone from Canopy.">
            <Glyph name="icons/walk-back" size={20} /> Walk back
          </button>
        </div>
      </div>

      <div className="grid-detail">
        <section className="card">
          <h2 className="overline">Trace</h2>
          <div className="map-scroll">
            <TraceMap nodes={map.nodes} edges={map.edges} label={`The path behind: ${flag.summary}`} />
          </div>
        </section>

        <section className="card stack">
          <h2 className="overline" style={{ margin: 0 }}>What happened</h2>
          <ol className="timeline">
            {flag.events.map((e) => (
              <li key={e.event_id} className={e.kind === 'money' || e.action === 'spend' ? 'flagged' : undefined}>
                <span className="mono muted">#{e.seq} · {fmtTime(e.ts)}</span>
                <span className="what">{e.summary}</span>
              </li>
            ))}
          </ol>
          <div className="inset stack" style={{ gap: 'var(--space-2)' }}>
            <p className="title" style={{ fontSize: 16 }}>Why this was flagged</p>
            <p className="body-sm">{rule.why}</p>
            <span className="mono muted">rule · {flag.rule}</span>
          </div>
        </section>
      </div>

      {around.length > 0 && (
        <section className="card section">
          <h2 className="overline">How these events connect</h2>
          {around.map((l) => <LinkLine key={l.link_id} link={l} onDecide={decide} />)}
        </section>
      )}
    </>
  )
}

function LinkLine({ link, onDecide }: {
  link: LinkRow
  onDecide: (t: 'link', id: string, d: 'confirmed' | 'dismissed') => void
}) {
  const judged = link.basis === 'judged'
  const suggested = link.status === 'suggested'
  return (
    <div className="link-row">
      <div className="head">
        <span className={`tag ${judged ? 'tag-judged' : 'tag-derived'}`}>{judged ? 'judged' : 'recorded'}</span>
        <span className="mono muted">#{link.from_seq} {link.kind.replace('_', ' ')} #{link.to_seq}</span>
        <span className="caption">
          {link.status === 'confirmed' && (judged ? `confirmed by ${link.last_review?.reviewer ?? 'owner'}` : 'from shared ids')}
          {suggested && 'a claim, not yet confirmed'}
          {link.status === 'dismissed' && 'dismissed'}
        </span>
      </div>
      <p className="body-sm" style={{ fontStyle: suggested ? 'italic' : undefined }}>
        {link.from_agent_name}: “{link.from_summary}” → {link.to_agent_name}: “{link.to_summary}”
      </p>
      {link.rationale && (
        <p className="caption">
          {judged ? "Canopy's model judged this link: " : ''}{link.rationale}
        </p>
      )}
      {judged && suggested && (
        <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
          <button className="btn btn-secondary btn-small" onClick={() => onDecide('link', link.link_id, 'confirmed')}>Confirm</button>
          <button className="btn btn-secondary btn-small" onClick={() => onDecide('link', link.link_id, 'dismissed')}>Dismiss</button>
        </div>
      )}
    </div>
  )
}
