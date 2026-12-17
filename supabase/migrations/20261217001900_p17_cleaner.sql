-- P17/M22: cleaner server, retensi notifikasi/draf yatim, dan riwayat transparan.

create table public.maintenance_runs (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  kind text not null default 'CACHE_CLEAN'
    check (kind in ('CACHE_CLEAN', 'SERVER_CLEAN', 'MANUAL_CLEAN')),
  status text not null default 'COMPLETED'
    check (status in ('COMPLETED', 'SKIPPED_BUSY', 'FAILED')),
  files_deleted integer not null default 0 check (files_deleted >= 0),
  bytes_freed bigint not null default 0 check (bytes_freed >= 0),
  notifications_deleted integer not null default 0 check (notifications_deleted >= 0),
  drafts_deleted integer not null default 0 check (drafts_deleted >= 0),
  details jsonb not null default '{}'::jsonb check (jsonb_typeof(details) = 'object'),
  started_at timestamptz not null default now(),
  completed_at timestamptz
);

alter table public.maintenance_runs enable row level security;
create policy maintenance_runs_tenant_select on public.maintenance_runs
for select to authenticated using (app.can_access_store(store_id));
create policy maintenance_runs_tenant_insert on public.maintenance_runs
for insert to authenticated with check (app.can_access_store(store_id));

grant select, insert on public.maintenance_runs to authenticated;

create or replace function public.run_server_cleaner(
  p_notification_days integer default 30
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_notifications integer := 0;
  v_drafts integer := 0;
  v_run_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_notification_days < 1 or p_notification_days > 3650 then
    raise exception 'Retensi notifikasi tidak valid.' using errcode = '22023';
  end if;
  with deleted as (
    delete from public.notifications
    where store_id = v_store_id
      and is_read = true
      and read_at is not null
      and read_at < now() - make_interval(days => p_notification_days)
    returning id
  )
  select count(*) into v_notifications from deleted;

  with deleted as (
    delete from public.drafts
    where store_id = v_store_id
      and (
        is_active = false
        or posted_at is not null
        or discarded_at is not null
      )
    returning id
  )
  select count(*) into v_drafts from deleted;

  insert into public.maintenance_runs(
    store_id, kind, status, notifications_deleted, drafts_deleted,
    details, completed_at
  ) values (
    v_store_id,
    'SERVER_CLEAN',
    'COMPLETED',
    v_notifications,
    v_drafts,
    jsonb_build_object('notification_retention_days', p_notification_days),
    now()
  )
  returning id into v_run_id;

  return jsonb_build_object(
    'status', 'COMPLETED',
    'run_id', v_run_id,
    'notifications_deleted', v_notifications,
    'drafts_deleted', v_drafts
  );
end;
$$;

create or replace function public.record_cleaner_run(
  p_files_deleted integer,
  p_bytes_freed bigint,
  p_status text default 'COMPLETED',
  p_details jsonb default '{}'::jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_status text := upper(trim(coalesce(p_status, 'COMPLETED')));
  v_run_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if v_status not in ('COMPLETED', 'SKIPPED_BUSY', 'FAILED') then
    raise exception 'Status cleaner tidak valid.' using errcode = '22023';
  end if;
  insert into public.maintenance_runs(
    store_id, kind, status, files_deleted, bytes_freed, details, completed_at
  ) values (
    v_store_id,
    'CACHE_CLEAN',
    v_status,
    greatest(coalesce(p_files_deleted, 0), 0),
    greatest(coalesce(p_bytes_freed, 0), 0),
    coalesce(p_details, '{}'::jsonb),
    case when v_status = 'FAILED' then null else now() end
  )
  returning id into v_run_id;
  return jsonb_build_object('status', 'OK', 'run_id', v_run_id);
end;
$$;

create or replace function public.get_cleaner_status()
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_last jsonb;
  v_totals jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select jsonb_build_object(
    'run_id', run.id,
    'kind', run.kind,
    'status', run.status,
    'files_deleted', run.files_deleted,
    'bytes_freed', run.bytes_freed,
    'notifications_deleted', run.notifications_deleted,
    'drafts_deleted', run.drafts_deleted,
    'started_at', run.started_at,
    'completed_at', run.completed_at,
    'details', run.details
  ) into v_last
  from public.maintenance_runs run
  where run.store_id = v_store_id
  order by run.started_at desc
  limit 1;
  select jsonb_build_object(
    'runs', count(*),
    'files_deleted', coalesce(sum(files_deleted), 0),
    'bytes_freed', coalesce(sum(bytes_freed), 0),
    'notifications_deleted', coalesce(sum(notifications_deleted), 0),
    'drafts_deleted', coalesce(sum(drafts_deleted), 0)
  ) into v_totals
  from public.maintenance_runs
  where store_id = v_store_id;
  return jsonb_build_object(
    'interval_minutes', 30,
    'protected', jsonb_build_array(
      'token sesi',
      'device_id',
      'buffer draf Hot Exit aktif',
      'catatan halaman/tab terakhir'
    ),
    'last_run', v_last,
    'totals', v_totals
  );
end;
$$;

grant execute on function public.run_server_cleaner(integer) to authenticated;
grant execute on function public.record_cleaner_run(integer, bigint, text, jsonb) to authenticated;
grant execute on function public.get_cleaner_status() to authenticated;