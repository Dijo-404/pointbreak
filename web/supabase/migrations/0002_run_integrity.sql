alter table public.runs add column reserved_usd numeric not null default 0 check (reserved_usd >= 0);
alter table public.run_results add column finish_reason text;

-- browsers may create and delete their own runs but never write server-owned columns
-- (status, spent_usd, reserved_usd, n_done, error, finished_at); the service role does that.
-- A later migration that adds a browser-writable column must grant it explicitly.
revoke insert, update on public.runs from anon, authenticated;
grant insert (user_id, name, model_id, provider, api_key_id, scope, status, max_usd, n_total, task_ids, settings)
  on public.runs to authenticated;

-- atomically hold p_amount against the cap; false when spent + held + p_amount would exceed max_usd
create function public.reserve_spend(p_run uuid, p_amount numeric) returns boolean
language plpgsql as $$
begin
  update public.runs
    set reserved_usd = reserved_usd + p_amount
    where id = p_run and spent_usd + reserved_usd + p_amount <= max_usd;
  return found;
end
$$;

-- release the hold and book the real cost
create function public.settle_spend(p_run uuid, p_reserved numeric, p_actual numeric) returns void
language sql as $$
  update public.runs
    set reserved_usd = greatest(reserved_usd - p_reserved, 0), spent_usd = spent_usd + p_actual
    where id = p_run;
$$;

revoke execute on function public.reserve_spend(uuid, numeric) from public, anon, authenticated;
revoke execute on function public.settle_spend(uuid, numeric, numeric) from public, anon, authenticated;
grant execute on function public.reserve_spend(uuid, numeric) to service_role;
grant execute on function public.settle_spend(uuid, numeric, numeric) to service_role;
