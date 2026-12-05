// Everything the screens read, loaded together so every count agrees.

import { useMemo } from 'react'
import {
  getChainStatus, getFlags, getGraph, getLinks, getTrace,
  type ChainStatus, type FlagRow, type GraphEdge, type GraphNode, type LinkRow, type TraceRow,
} from './data'
import { buildChains, namesFrom, type Chain, type Names } from './lineage'
import { useData } from './useData'

export interface Record {
  trace: TraceRow[]
  flags: FlagRow[]
  links: LinkRow[]
  chain: ChainStatus | undefined
  nodes: GraphNode[]
  edges: GraphEdge[]
  names: Names
  chains: Chain[]
}

async function load() {
  const [trace, flags, links, chain, graph] = await Promise.all([
    getTrace(), getFlags(), getLinks(), getChainStatus(), getGraph(),
  ])
  return { trace, flags, links, chain, ...graph }
}

export function useRecord() {
  const { data, error, reload } = useData(load)
  const record = useMemo<Record | undefined>(() => {
    if (!data) return undefined
    const names = namesFrom(data.nodes)
    return { ...data, names, chains: buildChains(data.trace, data.links, data.flags, names) }
  }, [data])
  return { record, error, reload }
}
