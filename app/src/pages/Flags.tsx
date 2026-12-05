// Flags inbox (design system 12.3), simplified: tabs Open · Fine · All over the card list.

import { useState } from 'react'
import { getFlags, review, type FlagRow } from '../data'
import { FlagCard } from '../components/Flags'
import { Glyph } from '../design'
import { useData } from '../useData'
import { OWNER } from '../owner'
import { CantReach } from './Home'

const TABS = ['Open', 'Fine', 'All'] as const

export function Flags() {
  const [tab, setTab] = useState<(typeof TABS)[number]>('Open')
  const { data, error, reload } = useData(getFlags)
  if (error) return <CantReach onRetry={reload} />
  if (!data) return <p className="muted">Loading flags…</p>

  const shown = data.filter((f) =>
    tab === 'All' ? true : tab === 'Open' ? f.status === 'open' : f.status !== 'open')

  const fine = async (flag: FlagRow) => {
    await review({ targetKind: 'flag', targetId: flag.flag_id, decision: 'reviewed', reviewer: OWNER })
    reload()
  }

  return (
    <div style={{ maxWidth: 720 }}>
      <h1 className="h1" style={{ marginBottom: 'var(--space-6)' }}>Flags</h1>
      <div className="nav" role="tablist" style={{ marginBottom: 'var(--space-6)', borderBottom: '1px solid var(--line)' }}>
        {TABS.map((t) => (
          <a key={t} role="tab" href="#" aria-selected={tab === t} className={tab === t ? 'active' : undefined}
            style={{ padding: 'var(--space-2) 0' }}
            onClick={(e) => { e.preventDefault(); setTab(t) }}>{t}</a>
        ))}
      </div>
      {shown.length === 0 ? (
        <div className="empty"><Glyph name="verdicts/clear" size={24} /><span>No flags in {tab}.</span></div>
      ) : (
        <div className="stack">{shown.map((f) => <FlagCard key={f.flag_id} flag={f} onFine={fine} />)}</div>
      )}
    </div>
  )
}
