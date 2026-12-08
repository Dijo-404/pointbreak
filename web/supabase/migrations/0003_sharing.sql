alter table public.runs add column public boolean not null default false;
alter table public.reports add column share_token text unique;

-- one row per public finished run and tier; main tasks only, no responses, keys or user ids
create view public.public_leaderboard as
select
  r.id as run_id,
  r.name,
  r.model_id,
  r.scope,
  r.finished_at,
  t.tier,
  count(*)::int as n,
  (count(*) filter (where t.correct))::int as k
from public.runs r
join public.run_results t on t.run_id = r.id
where r.public and r.status = 'done' and t.twin_of is null
group by r.id, r.name, r.model_id, r.scope, r.finished_at, t.tier;

-- only server code with the service role reads the view; browsers never do
revoke all on public.public_leaderboard from anon, authenticated;
grant select on public.public_leaderboard to service_role;
