create extension if not exists pgcrypto;

create table public.api_keys (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users (id) on delete cascade,
  label text not null check (char_length(label) between 1 and 60),
  provider text not null default 'openrouter' check (provider = 'openrouter'),
  last4 text not null,
  ciphertext text not null,
  created_at timestamptz not null default now()
);

create table public.runs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users (id) on delete cascade,
  name text not null check (char_length(name) between 1 and 80),
  model_id text not null,
  provider text not null default 'openrouter',
  api_key_id uuid references public.api_keys (id) on delete set null,
  scope text not null check (scope in ('quick', 'full')),
  status text not null default 'queued' check (status in ('queued', 'running', 'paused', 'done', 'failed', 'cancelled')),
  max_usd numeric not null default 2 check (max_usd > 0 and max_usd <= 25),
  spent_usd numeric not null default 0,
  n_total int not null,
  n_done int not null default 0,
  task_ids text[] not null,
  settings jsonb not null,
  error text,
  created_at timestamptz not null default now(),
  finished_at timestamptz
);

create table public.run_results (
  run_id uuid not null references public.runs (id) on delete cascade,
  task_id text not null,
  tier text not null,
  twin_of text,
  correct boolean not null,
  parse_fail boolean not null default false,
  parsed text[],
  response text,
  prompt_tokens int,
  completion_tokens int,
  cost_usd numeric,
  latency_ms int,
  error text,
  created_at timestamptz not null default now(),
  primary key (run_id, task_id)
);

create table public.reports (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users (id) on delete cascade,
  run_id uuid not null references public.runs (id) on delete cascade,
  title text not null,
  markdown text not null,
  created_at timestamptz not null default now()
);

create index runs_user_idx on public.runs (user_id, created_at desc);
create index api_keys_user_idx on public.api_keys (user_id);
create index reports_run_idx on public.reports (run_id);

alter table public.api_keys enable row level security;
alter table public.runs enable row level security;
alter table public.run_results enable row level security;
alter table public.reports enable row level security;

create policy api_keys_select on public.api_keys for select to authenticated using (user_id = auth.uid());
create policy api_keys_delete on public.api_keys for delete to authenticated using (user_id = auth.uid());

create policy runs_select on public.runs for select to authenticated using (user_id = auth.uid());
create policy runs_insert on public.runs for insert to authenticated with check (user_id = auth.uid());
create policy runs_update on public.runs for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy runs_delete on public.runs for delete to authenticated using (user_id = auth.uid());

create policy results_select on public.run_results for select to authenticated
  using (exists (select 1 from public.runs r where r.id = run_id and r.user_id = auth.uid()));

create policy reports_select on public.reports for select to authenticated using (user_id = auth.uid());
create policy reports_insert on public.reports for insert to authenticated with check (user_id = auth.uid());
create policy reports_delete on public.reports for delete to authenticated using (user_id = auth.uid());

-- the encrypted key is never readable by browsers; only server code with the service role reads it
revoke all on public.api_keys from anon, authenticated;
grant select (id, user_id, label, provider, last4, created_at) on public.api_keys to authenticated;
grant delete on public.api_keys to authenticated;
revoke all on public.run_results from anon, authenticated;
grant select on public.run_results to authenticated;
