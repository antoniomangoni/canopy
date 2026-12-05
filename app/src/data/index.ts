// The app's only door to data. Screens call these functions and never talk to
// Supabase directly. With VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY set they
// read the real views (docs/data-contract.md); without them they read mock data
// built from supabase/seed.sql, so screens can be built with no backend.

import { createClient, type SupabaseClient } from '@supabase/supabase-js'
import * as mock from './mock/views'
import type {
  ChainStatus, FlagRow, GraphEdge, GraphNode, LinkRow, ReviewInput, TraceRow,
} from './types'

export * from './types'

const url = import.meta.env.VITE_SUPABASE_URL as string | undefined
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined

const supabase: SupabaseClient | null = url && anonKey ? createClient(url, anonKey) : null

export const dataSource: 'supabase' | 'mock' = supabase ? 'supabase' : 'mock'
export const BUSINESS_ID = (import.meta.env.VITE_BUSINESS_ID as string | undefined) ?? 'harbour'

async function rows<T>(view: string, order?: string): Promise<T[]> {
  let q = supabase!.from(view).select('*').eq('business_id', BUSINESS_ID)
  if (order) q = q.order(order)
  const { data, error } = await q
  if (error) throw error
  return data as T[]
}

export async function getTrace(agentId?: string): Promise<TraceRow[]> {
  if (!supabase) {
    const all = mock.traceRows()
    return agentId ? all.filter((r) => r.agent_id === agentId) : all
  }
  const all = await rows<TraceRow>('v_trace', 'seq')
  return agentId ? all.filter((r) => r.agent_id === agentId) : all
}

export async function getFlags(): Promise<FlagRow[]> {
  const all = supabase ? await rows<FlagRow>('v_flags') : mock.flagRows()
  // Open first, newest first (design system 11.2).
  const rank = { open: 0, reviewed: 1, dismissed: 1 } as const
  return [...all].sort((a, b) => rank[a.status] - rank[b.status] || b.last_ts.localeCompare(a.last_ts))
}

export async function getFlag(flagId: string): Promise<FlagRow | undefined> {
  return (await getFlags()).find((f) => f.flag_id === flagId)
}

export async function getLinks(): Promise<LinkRow[]> {
  return supabase ? rows<LinkRow>('v_links') : mock.linkRows()
}

export async function getChainStatus(): Promise<ChainStatus | undefined> {
  if (!supabase) return mock.chainStatus()
  return (await rows<ChainStatus>('v_chain_status'))[0]
}

export async function getGraph(): Promise<{ nodes: GraphNode[]; edges: GraphEdge[] }> {
  if (!supabase) return { nodes: mock.graphNodes(), edges: mock.graphEdges() }
  const [nodes, edges] = await Promise.all([
    rows<GraphNode>('v_graph_nodes'), rows<GraphEdge>('v_graph_edges'),
  ])
  return { nodes, edges }
}

/** The app's one write: an owner's decision on a flag or link. */
export async function review(input: ReviewInput): Promise<void> {
  if (!supabase) {
    mock.addReview(input.targetKind, input.targetId, input.decision, input.reason, input.reviewer)
    return
  }
  const { error } = await supabase.rpc('review', {
    p_target_kind: input.targetKind,
    p_target_id: input.targetId,
    p_decision: input.decision,
    p_reason: input.reason ?? null,
    p_reviewer: input.reviewer,
  })
  if (error) throw error
}

export const businessName = mock.BUSINESS.name
