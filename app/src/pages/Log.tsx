// Auditor log (design system 12.4): the whole record, hash-chained, dense by design.

import { getChainStatus, getFlags, getTrace } from '../data'
import { ChainFooter, LogTable } from '../components/LogTable'
import { useData } from '../useData'
import { CantReach } from './Home'

export function Log() {
  const { data, error, reload } = useData(async () => {
    const [trace, flags, chain] = await Promise.all([getTrace(), getFlags(), getChainStatus()])
    return { trace, flags, chain }
  })
  if (error) return <CantReach onRetry={reload} />
  if (!data) return <p className="muted">Loading the record…</p>

  return (
    <>
      <h1 className="h1">The record</h1>
      <p className="body-sm muted" style={{ margin: 'var(--space-2) 0 var(--space-6)' }}>
        Append-only and hash-chained. Each row names the hash of the row before it.
      </p>
      <section className="card" style={{ padding: 0 }}>
        <LogTable rows={data.trace} flags={data.flags} />
        <ChainFooter chain={data.chain} />
      </section>
      {data.chain?.head_hash && (
        <p className="mono muted" style={{ marginTop: 'var(--space-4)', wordBreak: 'break-all' }}>
          head · {data.chain.head_hash}
        </p>
      )}
    </>
  )
}
