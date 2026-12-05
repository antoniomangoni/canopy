import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Lineage } from '../components/Lineage'
import { review, type FlagRow } from '../data'
import { asTitle, fmtWhen, Glyph, RULES } from '../design'
import { dayKey } from '../lineage'
import type { Record } from '../record'

const REVIEWER = (import.meta.env.VITE_REVIEWER as string | undefined) ?? 'dana'

export function Flags({ record, reload }: { record: Record; reload: () => void }) {
  const [params] = useSearchParams()
  const focus = params.get('flag')
  const open = record.flags.filter((f) => f.status === 'open')
  const done = record.flags.filter((f) => f.status !== 'open')

  return (
    <>
      <div className="page-head"><h1>Flags</h1></div>
      <p className={open.length ? 'verdict verdict-bad' : 'verdict'}>
        {open.length ? `${open.length} ${open.length === 1 ? 'rule' : 'rules'} broken, waiting for you` : 'Nothing needs you'}
      </p>
      <div className="stack">
        {open.map((f) => <FlagCard key={f.flag_id} flag={f} record={record} reload={reload} focus={f.flag_id === focus} />)}
      </div>
      {done.length > 0 && (
        <>
          <p className="overline section">Looked at</p>
          <div className="stack">
            {done.map((f) => <FlagCard key={f.flag_id} flag={f} record={record} reload={reload} focus={f.flag_id === focus} />)}
          </div>
        </>
      )}
    </>
  )
}

function FlagCard({ flag, record, reload, focus }: { flag: FlagRow; record: Record; reload: () => void; focus: boolean }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const ref = useRef<HTMLElement>(null)
  useEffect(() => { if (focus) ref.current?.scrollIntoView({ block: 'center' }) }, [focus])
  const rule = RULES[flag.rule]
  const chain = record.chains.find((c) => c.flags.some((f) => f.flag_id === flag.flag_id))
  const isOpen = flag.status === 'open'

  const tick = async () => {
    setBusy(true)
    setError(null)
    try {
      await review({ targetKind: 'flag', targetId: flag.flag_id, decision: 'reviewed', reviewer: REVIEWER })
      reload()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section ref={ref} className={[isOpen ? 'card card-flag' : 'card card-done', focus && 'card-focus'].filter(Boolean).join(' ')}>
      <div className="card-head">
        <span className="chips">
          <span className={isOpen ? 'chip chip-flag' : 'chip'}><Glyph name={rule.glyph} size={18} />{rule.label}</span>
          <span className="mono muted">{flag.rule}</span>
        </span>
        <span className="caption">
          {fmtWhen(flag.last_ts)} · {flag.agent_names.join(', ')} · <Link className="link" to={`/?day=${dayKey(flag.last_ts)}`}>see the day</Link>
        </span>
      </div>
      <p className="flag-title">{asTitle(flag.summary)}</p>
      <p className="muted">{rule.why}</p>
      {isOpen && chain && <Lineage chain={chain} links={record.links} />}
      <div className="card-foot">
        {isOpen
          ? <button type="button" className="btn" disabled={busy} onClick={tick}><Glyph name="icons/tick" size={18} />This was fine</button>
          : <span className="caption">Fine · {flag.last_review?.reviewer} {flag.last_review && fmtWhen(flag.last_review.created_at)}</span>}
        {error && <p className="error">Couldn't save: {error}</p>}
      </div>
    </section>
  )
}
