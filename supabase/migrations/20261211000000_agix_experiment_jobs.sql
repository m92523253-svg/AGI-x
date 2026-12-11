create table if not exists public.agix_experiment_jobs (
  job_id uuid primary key,
  experiment_type text not null check (experiment_type = 'experiment-002'),
  status text not null check (status in ('queued','running','completed','failed')),
  request jsonb not null,
  result jsonb,
  error text,
  created_at timestamptz not null default now(),
  started_at timestamptz,
  completed_at timestamptz,
  updated_at timestamptz not null default now(),
  attempt_count integer not null default 0 check (attempt_count >= 0)
);

alter table public.agix_experiment_jobs enable row level security;
revoke all on table public.agix_experiment_jobs from anon, authenticated;
grant all on table public.agix_experiment_jobs to service_role;

create index if not exists agix_experiment_jobs_status_created_idx
  on public.agix_experiment_jobs (status, created_at);
create index if not exists agix_experiment_jobs_updated_idx
  on public.agix_experiment_jobs (updated_at desc);

create or replace function public.claim_next_agix_experiment_job()
returns setof public.agix_experiment_jobs
language sql
security invoker
set search_path = ''
as $$
  update public.agix_experiment_jobs as j
  set status = 'running',
      started_at = now(),
      updated_at = now(),
      error = null,
      attempt_count = attempt_count + 1
  where j.job_id = (
    select q.job_id
    from public.agix_experiment_jobs as q
    where q.status = 'queued'
    order by q.created_at, q.job_id
    for update skip locked
    limit 1
  )
  returning j.*;
$$;

revoke all on function public.claim_next_agix_experiment_job() from public, anon, authenticated;
grant execute on function public.claim_next_agix_experiment_job() to service_role;

create or replace function public.submit_agix_experiment_job(
  p_job_id uuid,
  p_request jsonb,
  p_max_outstanding integer
)
returns public.agix_experiment_jobs
language plpgsql
security invoker
set search_path = ''
as $$
declare
  current_count integer;
  inserted public.agix_experiment_jobs;
begin
  perform pg_advisory_xact_lock(hashtextextended('agix_experiment_job_queue', 0));
  select count(*) into current_count
  from public.agix_experiment_jobs
  where status in ('queued', 'running');
  if current_count >= p_max_outstanding then
    raise exception 'Experiment queue is full (% outstanding jobs)', p_max_outstanding
      using errcode = 'P0001';
  end if;
  insert into public.agix_experiment_jobs (
    job_id, experiment_type, status, request, created_at, updated_at
  ) values (
    p_job_id, 'experiment-002', 'queued', p_request, now(), now()
  ) returning * into inserted;
  return inserted;
end;
$$;

revoke all on function public.submit_agix_experiment_job(uuid, jsonb, integer) from public, anon, authenticated;
grant execute on function public.submit_agix_experiment_job(uuid, jsonb, integer) to service_role;
