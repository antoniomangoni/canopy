-- ingest_events(): the one way events enter the log (docs/specs/B3-ingest.md).
-- Appends a batch of event rows in array order, holding the business's chain
-- lock for the whole batch so the batch is contiguous in seq. A PostgREST bulk
-- insert does not promise to keep array order, and seq follows insertion order.
-- Only the mapped columns are written; seq, recorded_at, prev_hash, hash and id
-- come from the chain trigger and the column defaults. A span already loaded
-- (same business, trace id and span id) is skipped. A row older than the latest
-- event already in the log is appended and counted as late.

create function ingest_events(p_business_id text, p_events jsonb)
returns table (inserted int, late int)
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_elem      jsonb;
  v_ts        timestamptz;
  v_latest_ts timestamptz;
  v_rows      int;
begin
  if p_business_id is null or btrim(p_business_id) = '' then
    raise exception 'ingest_events: p_business_id is required' using errcode = '22023';
  end if;
  if p_events is null or jsonb_typeof(p_events) <> 'array' then
    raise exception 'ingest_events: p_events must be a JSON array' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtext('canopy:' || p_business_id));

  select max(e.ts) into v_latest_ts from events e where e.business_id = p_business_id;
  inserted := 0;
  late := 0;

  for v_elem in select value from jsonb_array_elements(p_events) with ordinality order by ordinality loop
    if coalesce(btrim(v_elem->>'otel_trace_id'), '') = ''
       or coalesce(btrim(v_elem->>'otel_span_id'), '') = '' then
      raise exception 'ingest_events: every event needs otel_trace_id and otel_span_id'
        using errcode = '23502';
    end if;
    if jsonb_typeof(v_elem->'payload') is distinct from 'object' then
      raise exception 'ingest_events: payload must be a JSON object (span %)', v_elem->>'otel_span_id'
        using errcode = '22023';
    end if;
    v_ts := (v_elem->>'ts')::timestamptz;

    insert into events (business_id, agent_id, ts, kind, model, to_agent_id, to_party_id,
                        entry_point, origin_party_id, otel_trace_id, otel_span_id, payload)
    values (p_business_id, v_elem->>'agent_id', v_ts, v_elem->>'kind', v_elem->>'model',
            v_elem->>'to_agent_id', v_elem->>'to_party_id', v_elem->>'entry_point',
            v_elem->>'origin_party_id', v_elem->>'otel_trace_id', v_elem->>'otel_span_id',
            v_elem->'payload')
    on conflict (business_id, otel_trace_id, otel_span_id) do nothing;

    get diagnostics v_rows = row_count;
    if v_rows = 1 then
      inserted := inserted + 1;
      if v_latest_ts is not null and v_ts < v_latest_ts then
        late := late + 1;
      end if;
      if v_latest_ts is null or v_ts > v_latest_ts then
        v_latest_ts := v_ts;
      end if;
    end if;
  end loop;

  return next;
end $$;

-- Supabase grants execute on new functions to anon and authenticated by default,
-- separately from public, so revoke from each.
revoke execute on function ingest_events(text, jsonb) from public, anon, authenticated;
grant execute on function ingest_events(text, jsonb) to service_role;
