-- P2: autentikasi pendukung, batas tiga perangkat atomik, dan sesi.

create table public.auth_login_guards (
  login_key text primary key check (length(login_key) between 3 and 320),
  failed_count integer not null default 0 check (failed_count >= 0),
  next_allowed_at timestamptz,
  last_failed_at timestamptz,
  updated_at timestamptz not null default now()
);

alter table public.auth_login_guards enable row level security;
revoke all on public.auth_login_guards from anon, authenticated;

create or replace function app.active_devices_json(target_store_id uuid)
returns jsonb
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select coalesce(jsonb_agg(jsonb_build_object(
    'id', d.id,
    'computer_name', d.computer_name,
    'device_label', d.device_label,
    'registered_at', d.registered_at,
    'last_seen_at', d.last_seen_at,
    'is_current', d.id = app.current_device_id()
  ) order by d.last_seen_at desc), '[]'::jsonb)
  from public.devices d
  where d.store_id = target_store_id
    and d.revoked_at is null;
$$;

create or replace function public.bootstrap_store(
  p_store_name text,
  p_display_name text,
  p_email text
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_user_id uuid := app.current_user_id();
  v_store_id uuid;
  v_email text := lower(trim(p_email));
begin
  if v_user_id is null then
    raise exception 'AUTH_REQUIRED' using errcode = '42501';
  end if;
  if length(trim(p_store_name)) < 2 or length(trim(p_display_name)) < 1 then
    raise exception 'INVALID_PROFILE' using errcode = '22023';
  end if;
  if v_email !~ '^[^@[:space:]]+@[^@[:space:]]+[.][^@[:space:]]+$' then
    raise exception 'INVALID_EMAIL' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtextextended(v_user_id::text, 0));

  select u.store_id into v_store_id from public.users u where u.id = v_user_id;
  if v_store_id is not null then
    return json_build_object('status', 'EXISTS', 'store_id', v_store_id, 'user_id', v_user_id);
  end if;

  insert into public.stores(owner_user_id, name, email)
  values (v_user_id, trim(p_store_name), v_email)
  returning id into v_store_id;

  insert into public.users(id, store_id, display_name, email)
  values (v_user_id, v_store_id, trim(p_display_name), v_email);

  insert into public.profiles(store_id, entity_name, email)
  values (v_store_id, trim(p_store_name), v_email);

  return json_build_object('status', 'CREATED', 'store_id', v_store_id, 'user_id', v_user_id);
end;
$$;

create or replace function public.register_device(
  p_device_id uuid,
  p_computer_name text,
  p_device_label text default ''
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_user_id uuid := app.current_user_id();
  v_store_id uuid;
  v_existing public.devices%rowtype;
  v_device_exists boolean := false;
  v_active_count integer;
  v_devices jsonb;
begin
  if v_user_id is null then
    raise exception 'AUTH_REQUIRED' using errcode = '42501';
  end if;
  if p_device_id is null or length(trim(p_computer_name)) < 1 then
    raise exception 'INVALID_DEVICE' using errcode = '22023';
  end if;

  select u.store_id into v_store_id from public.users u where u.id = v_user_id;
  if v_store_id is null then
    raise exception 'STORE_NOT_READY' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text, 0));

  select * into v_existing
  from public.devices d
  where d.id = p_device_id
  for update;
  v_device_exists := found;

  if v_device_exists and v_existing.store_id <> v_store_id then
    return json_build_object('status', 'DEVICE_ID_CONFLICT', 'device_id', p_device_id);
  end if;

  if v_device_exists and v_existing.revoked_at is null then
    update public.devices
    set last_seen_at = now(), computer_name = trim(p_computer_name),
        device_label = coalesce(p_device_label, '')
    where id = p_device_id;
    return json_build_object(
      'status', 'OK',
      'device_id', p_device_id,
      'devices', app.active_devices_json(v_store_id)
    );
  end if;

  select count(*) into v_active_count
  from public.devices d
  where d.store_id = v_store_id and d.revoked_at is null;

  if v_active_count >= 3 then
    select app.active_devices_json(v_store_id) into v_devices;
    return json_build_object('status', 'DEVICE_LIMIT', 'devices', v_devices);
  end if;

  if v_device_exists then
    update public.devices
    set revoked_at = null, revoked_reason = null, registered_at = now(),
        last_seen_at = now(), computer_name = trim(p_computer_name),
        device_label = coalesce(p_device_label, '')
    where id = p_device_id;
  else
    insert into public.devices(id, store_id, computer_name, device_label)
    values (p_device_id, v_store_id, trim(p_computer_name), coalesce(p_device_label, ''));
  end if;

  return json_build_object(
    'status', 'OK',
    'device_id', p_device_id,
    'devices', app.active_devices_json(v_store_id)
  );
end;
$$;

create or replace function public.list_my_devices()
returns json
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid;
begin
  if app.current_user_id() is null then
    raise exception 'AUTH_REQUIRED' using errcode = '42501';
  end if;
  select u.store_id into v_store_id from public.users u where u.id = app.current_user_id();
  if v_store_id is null then
    return json_build_object('status', 'STORE_NOT_READY', 'devices', '[]'::jsonb);
  end if;
  return json_build_object('status', 'OK', 'devices', app.active_devices_json(v_store_id));
end;
$$;

create or replace function public.revoke_my_device(p_device_id uuid)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid;
  v_revoked integer;
begin
  if app.current_user_id() is null then
    raise exception 'AUTH_REQUIRED' using errcode = '42501';
  end if;
  select u.store_id into v_store_id from public.users u where u.id = app.current_user_id();
  if v_store_id is null then
    raise exception 'STORE_NOT_READY' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text, 0));
  update public.devices
  set revoked_at = now(), revoked_reason = 'Dicabut oleh Kasir'
  where id = p_device_id and store_id = v_store_id and revoked_at is null;
  get diagnostics v_revoked = row_count;

  return json_build_object(
    'status', case when v_revoked = 1 then 'REVOKED' else 'NOT_FOUND' end,
    'devices', app.active_devices_json(v_store_id)
  );
end;
$$;

create or replace function public.touch_my_device()
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_device_id uuid := app.current_device_id();
  v_store_id uuid;
  v_updated integer;
begin
  if app.current_user_id() is null or v_device_id is null then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  select u.store_id into v_store_id from public.users u where u.id = app.current_user_id();
  update public.devices
  set last_seen_at = now()
  where id = v_device_id and store_id = v_store_id and revoked_at is null;
  get diagnostics v_updated = row_count;
  if v_updated <> 1 then
    return json_build_object('status', 'DEVICE_INVALID');
  end if;
  return json_build_object('status', 'OK', 'server_time', now());
end;
$$;

-- Jeda bertahap tanpa membocorkan apakah email terdaftar.
create or replace function public.check_login_allowed(p_email text)
returns json
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_key text := lower(trim(p_email));
  v_guard public.auth_login_guards%rowtype;
  v_retry integer := 0;
begin
  if length(v_key) < 3 then
    return json_build_object('allowed', true, 'retry_after_seconds', 0);
  end if;
  select * into v_guard from public.auth_login_guards where login_key = v_key;
  if found and v_guard.next_allowed_at is not null and v_guard.next_allowed_at > now() then
    v_retry := greatest(1, ceil(extract(epoch from (v_guard.next_allowed_at - now())))::integer);
    return json_build_object('allowed', false, 'retry_after_seconds', v_retry);
  end if;
  return json_build_object('allowed', true, 'retry_after_seconds', 0);
end;
$$;

create or replace function public.record_login_failure(p_email text)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_key text := lower(trim(p_email));
  v_count integer;
  v_delay integer;
begin
  if length(v_key) < 3 then
    return json_build_object('retry_after_seconds', 0);
  end if;

  insert into public.auth_login_guards(login_key, failed_count, last_failed_at)
  values (v_key, 1, now())
  on conflict (login_key) do update
  set failed_count = public.auth_login_guards.failed_count + 1,
      last_failed_at = now(),
      updated_at = now()
  returning failed_count into v_count;

  v_delay := case
    when v_count >= 10 then 1800
    when v_count >= 7 then 600
    when v_count >= 5 then 120
    when v_count >= 3 then 30
    else 0
  end;

  update public.auth_login_guards
  set next_allowed_at = case when v_delay = 0 then null else now() + make_interval(secs => v_delay) end,
      updated_at = now()
  where login_key = v_key;

  return json_build_object('retry_after_seconds', v_delay);
end;
$$;

create or replace function public.record_login_success(p_email text)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_key text := lower(trim(p_email));
begin
  if app.current_user_id() is null then
    raise exception 'AUTH_REQUIRED' using errcode = '42501';
  end if;
  if not exists (
    select 1 from auth.users au
    where au.id = app.current_user_id() and lower(au.email) = v_key
  ) then
    raise exception 'AUTH_EMAIL_MISMATCH' using errcode = '42501';
  end if;
  delete from public.auth_login_guards where login_key = v_key;
  return json_build_object('status', 'OK');
end;
$$;

revoke all on function public.bootstrap_store(text, text, text) from public;
revoke all on function public.register_device(uuid, text, text) from public;
revoke all on function public.list_my_devices() from public;
revoke all on function public.revoke_my_device(uuid) from public;
revoke all on function public.touch_my_device() from public;
revoke all on function public.check_login_allowed(text) from public;
revoke all on function public.record_login_failure(text) from public;
revoke all on function public.record_login_success(text) from public;

grant execute on function public.bootstrap_store(text, text, text) to authenticated;
grant execute on function public.register_device(uuid, text, text) to authenticated;
grant execute on function public.list_my_devices() to authenticated;
grant execute on function public.revoke_my_device(uuid) to authenticated;
grant execute on function public.touch_my_device() to authenticated;
grant execute on function public.check_login_allowed(text) to anon, authenticated;
grant execute on function public.record_login_failure(text) to anon, authenticated;
grant execute on function public.record_login_success(text) to authenticated;

-- Ketatkan akses bootstrap: setelah P2 semua pembuatan toko/akun melewati RPC.
drop policy if exists stores_bootstrap_insert on public.stores;
drop policy if exists users_bootstrap_insert on public.users;
drop policy if exists users_self_or_device_select on public.users;
drop policy if exists users_self_update on public.users;

create policy users_device_select on public.users
for select to authenticated
using (app.can_access_store(store_id));

create policy users_device_update on public.users
for update to authenticated
using (app.can_access_store(store_id))
with check (app.can_access_store(store_id) and id = app.current_user_id());

revoke insert on public.stores from authenticated;
revoke insert on public.users from authenticated;

drop policy if exists stores_member_select on public.stores;
create policy stores_device_select on public.stores
for select to authenticated
using (app.can_access_store(id));
