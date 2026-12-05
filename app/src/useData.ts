import { useCallback, useEffect, useState } from 'react'

/** Load data once, with a reload for after a write. */
export function useData<T>(load: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | undefined>(undefined)
  const [error, setError] = useState<Error | undefined>(undefined)
  const [tick, setTick] = useState(0)

  useEffect(() => {
    let live = true
    load().then(
      (d) => { if (live) { setData(d); setError(undefined) } },
      (e: unknown) => { if (live) setError(e instanceof Error ? e : new Error(String(e))) },
    )
    return () => { live = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tick, ...deps])

  const reload = useCallback(() => setTick((t) => t + 1), [])
  return { data, error, reload }
}
