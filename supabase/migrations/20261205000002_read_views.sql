-- Read side: the views the frontend (canopy-app, built in Lovable) reads.
-- Their columns are the data contract, documented in docs/data-contract.md.
-- The frontend reads with the anon key and can only select. All writes come
-- from the Python pipeline with the service key, which bypasses RLS.

alter table businesses enable row level security;
alter table agents     enable row level security;
alter table parties    enable row level security;
alter table events     enable row level security;
alter table classifications enable row level security;
alter table links      enable row level security;
alter table flags      enable row level security;

create policy read_all on businesses for select to anon, authenticated using (true);
create policy read_all on agents     for select to anon, authenticated using (true);
create policy read_all on parties    for select to anon, authenticated using (true);
create policy read_all on events     for select to anon, authenticated using (true);
create policy read_all on classifications for select to anon, authenticated using (true);
create policy read_all on links      for select to anon, authenticated using (true);
create policy read_all on flags      for select to anon, authenticated using (true);

revoke insert, update, delete, truncate on businesses, agents, parties, events, classifications, links, flags
  from anon, authenticated;
grant usage on schema public to anon, authenticated;
grant select on businesses, agents, parties, events, classifications, links, flags to anon, authenticated;

-- One agent's trace, and the whole event log in order when not filtered by agent.
-- action and is_commitment come from classifications: null and false until
-- `canopy classify` has run.
create view v_trace with (security_invoker = true) as
select
  e.id               as event_id,
  e.business_id,
  e.seq,
  e.ts,
  e.agent_id,
  a.name             as agent_name,
  e.kind,
  c.action,
  e.model,
  e.payload->>'summary' as summary,
  e.payload,
  e.to_agent_id,
  e.to_party_id,
  e.kind = 'input'   as is_input,
  e.entry_point,
  e.origin_party_id,
  o.name             as origin_name,
  o.kind             as origin_kind,
  coalesce(c.is_commitment, false) as is_commitment,
  exists (select 1 from flags f where e.id = any (f.event_ids)) as is_flagged,
  e.prev_hash,
  e.hash
from events e
join agents a  on a.business_id = e.business_id and a.id = e.agent_id
left join classifications c on c.event_id = e.id
left join parties o on o.business_id = e.business_id and o.id = e.origin_party_id;

-- One row per flag, with the events it marks.
create view v_flags with (security_invoker = true) as
select
  f.id               as flag_id,
  f.business_id,
  f.rule,
  f.summary,
  f.status,
  f.created_at,
  cardinality(f.event_ids) as event_count,
  min(t.ts)          as first_ts,
  max(t.ts)          as last_ts,
  array_agg(distinct t.agent_id)   as agent_ids,
  array_agg(distinct t.agent_name) as agent_names,
  jsonb_agg(jsonb_build_object(
      'event_id', t.event_id, 'seq', t.seq, 'ts', t.ts, 'agent_id', t.agent_id,
      'agent_name', t.agent_name, 'kind', t.kind, 'action', t.action,
      'summary', t.summary)
    order by t.seq)  as events
from flags f
join v_trace t on t.event_id = any (f.event_ids)
group by f.id;

-- Links between events, with both ends readable.
create view v_links with (security_invoker = true) as
select
  l.id               as link_id,
  l.business_id,
  l.kind,
  l.basis,
  l.rationale,
  l.evidence,
  l.from_event,
  fe.seq             as from_seq,
  fe.agent_name      as from_agent_name,
  fe.summary         as from_summary,
  l.to_event,
  te.seq             as to_seq,
  te.agent_name      as to_agent_name,
  te.summary         as to_summary
from links l
join v_trace fe on fe.event_id = l.from_event
join v_trace te on te.event_id = l.to_event;

-- Who interacted with whom: one edge per (source, target, kind), counted.
-- Node ids: 'agent:<id>', 'party:<id>', and 'system' for the business's own
-- environment (files, terminal, browser) when a tool call names no recipient.
create view v_graph_edges with (security_invoker = true) as
with ends as (
  select
    e.business_id,
    e.kind,
    t.is_flagged,
    case when e.kind = 'input' then 'party:' || e.origin_party_id
         else 'agent:' || e.agent_id end as source,
    case when e.kind = 'input'         then 'agent:' || e.agent_id
         when e.to_agent_id is not null then 'agent:' || e.to_agent_id
         when e.to_party_id is not null then 'party:' || e.to_party_id
         when e.kind in ('tool_call', 'money') then 'system'
         else null end as target
  from events e
  join v_trace t on t.event_id = e.id
)
select business_id, source, target, kind,
       count(*)                            as event_count,
       count(*) filter (where is_flagged)  as flagged_count
from ends
where target is not null
group by business_id, source, target, kind;

create view v_graph_nodes with (security_invoker = true) as
select a.business_id, 'agent:' || a.id as node_id, 'agent' as node_type,
       a.name as label, a.role as subkind
from agents a
union all
select p.business_id, 'party:' || p.id, 'party', p.name, p.kind
from parties p
union all
select b.id, 'system', 'system', 'System', null
from businesses b;

-- Is the record intact? One row per business.
create view v_chain_status with (security_invoker = true) as
select * from verify_chain();

grant select on v_trace, v_flags, v_links, v_graph_edges, v_graph_nodes, v_chain_status
  to anon, authenticated;
grant execute on function verify_chain(text), canopy_event_hash(events) to anon, authenticated;
