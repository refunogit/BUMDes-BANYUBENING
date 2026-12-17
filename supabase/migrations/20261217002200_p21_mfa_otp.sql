-- P21: Google OAuth + OTP MFA, trusted device, dan gerbang server sebelum akses kasir.
--
-- Prinsip: sesi Supabase Auth saja belum cukup. Perangkat harus memiliki
-- mfa_verified_at, trusted_at, dan sesi Auth yang sudah lolos OTP sebelum
-- app.is_active_device() bernilai true.

alter table public.devices
  add column if not exists mfa_verified_at timestamptz,
  add column if not exists trusted_at timestamptz,
  add column if not exists mfa_session_id uuid;

create index if not exists devices_store_trusted_idx
  on public.devices(store_id, revoked_at, trusted_at, mfa_verified_at);

create table public.auth_otp_challenges (
  id uuid primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  store_id uuid not null references public.stores(id) on delete cascade,
  device_id uuid not null references public.devices(id) on delete cascade,
  auth_session_id uuid not null,
  channel text not null check (channel in ('email', 'whatsapp')),
  destination_hint text not null check (length(destination_hint) between 3 and 160),
  code_hmac text not null check (code_hmac ~ '^[0-9a-f]{64}$'),
  expires_at timestamptz not null,
  attempts integer not null default 0 check (attempts between 0 and 3),
  max_attempts integer not null default 3 check (max_attempts = 3),
  consumed_at timestamptz,
  invalidated_at timestamptz,
  created_at timestamptz not null default now()
);

create index auth_otp_challenges_user_device_created_idx
  on public.auth_otp_challenges(user_id, device_id, created_at desc);
create index auth_otp_challenges_active_idx
  on public.auth_otp_challenges(user_id, device_id, expires_at)
  where consumed_at is null and invalidated_at is null;

alter table public.auth_otp_challenges enable row level security;
revoke all on public.auth_otp_challenges from anon, authenticated;

-- Sesi Auth berbeda untuk setiap login. Binding ini mencegah sesi pending
-- memakai header x-device-id milik perangkat trusted lain untuk membaca data.
create or replace function app.current_session_id()
returns uuid
language plpgsql
stable
set search_path = public, pg_temp
as $$
declare
  raw_session text;
  raw_claims text;
begin
  raw_session := nullif(current_setting('request.jwt.claim.session_id', true), '');
  if raw_session is null then
    raw_claims := nullif(current_setting('request.jwt.claims', true), '');
    if raw_claims is not null then
      raw_session := raw_claims::jsonb ->> 'session_id';
    end if;
  end if;
  return raw_session::uuid;
exception
  when others then
    return null;
end;
$$;

revoke all on function app.current_session_id() from public, anon;
grant execute on function app.current_session_id() to authenticated;

-- Hanya sesi yang sudah lolos OTP pada perangkat trusted yang dapat membaca data.
create or replace function app.is_active_device()
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1
    from public.devices d
    join public.users u on u.store_id = d.store_id
    where u.id = app.current_user_id()
      and d.id = app.current_device_id()
      and d.revoked_at is null
      and d.mfa_verified_at is not null
      and d.trusted_at is not null
      and d.mfa_session_id = app.current_session_id()
      and app.current_session_id() is not null
  );
$$;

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
    'trusted_at', d.trusted_at,
    'is_current', d.id = app.current_device_id()
  ) order by d.last_seen_at desc), '[]'::jsonb)
  from public.devices d
  where d.store_id = target_store_id
    and d.revoked_at is null
    and d.mfa_verified_at is not null
    and d.trusted_at is not null;
$$;

-- Registrasi awal tidak lagi membuka akses. Status OTP_REQUIRED berarti sesi Auth
-- sudah ada, tetapi seluruh akses tenant tetap tertutup oleh RLS.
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
  v_pending_count integer;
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

  select count(*) into v_active_count
  from public.devices d
  where d.store_id = v_store_id
    and d.revoked_at is null
    and d.mfa_verified_at is not null
    and d.trusted_at is not null;

  if v_device_exists and v_existing.revoked_at is null then
    update public.devices
    set last_seen_at = now(), computer_name = trim(p_computer_name),
        device_label = coalesce(p_device_label, '')
    where id = p_device_id;

    if v_existing.mfa_verified_at is not null and v_existing.trusted_at is not null then
      if v_existing.mfa_session_id is not null
         and v_existing.mfa_session_id = app.current_session_id() then
        return json_build_object(
          'status', 'OK',
          'device_id', p_device_id,
          'trusted', true,
          'devices', app.active_devices_json(v_store_id)
        );
      end if;
      -- Login baru pada perangkat trusted tetap membutuhkan OTP karena sesi
      -- Auth-nya belum terikat. Ini mencegah sesi pending menumpang sesi lama.
      return json_build_object(
        'status', 'OTP_REQUIRED',
        'device_id', p_device_id,
        'trusted', false,
        'devices', app.active_devices_json(v_store_id)
      );
    end if;
    if v_active_count >= 3 then
      return json_build_object(
        'status', 'DEVICE_LIMIT',
        'devices', app.active_devices_json(v_store_id)
      );
    end if;

    return json_build_object(
      'status', 'OTP_REQUIRED',
      'device_id', p_device_id,
      'trusted', false,
      'devices', app.active_devices_json(v_store_id)
    );
  end if;

  if v_active_count >= 3 then
    select app.active_devices_json(v_store_id) into v_devices;
    return json_build_object('status', 'DEVICE_LIMIT', 'devices', v_devices);
  end if;

  if not v_device_exists then
    select count(*) into v_pending_count
    from public.devices d
    where d.store_id = v_store_id
      and d.revoked_at is null
      and (d.mfa_verified_at is null or d.trusted_at is null);
    if v_pending_count >= 10 then
      return json_build_object('status', 'DEVICE_LIMIT', 'devices', app.active_devices_json(v_store_id));
    end if;
  end if;

  if v_device_exists then
    update public.devices
    set revoked_at = null, revoked_reason = null, registered_at = now(),
        last_seen_at = now(), computer_name = trim(p_computer_name),
        device_label = coalesce(p_device_label, ''),
        mfa_verified_at = null, trusted_at = null, mfa_session_id = null
    where id = p_device_id;
  else
    insert into public.devices(
      id, store_id, computer_name, device_label, mfa_verified_at, trusted_at
    ) values (
      p_device_id, v_store_id, trim(p_computer_name), coalesce(p_device_label, ''), null, null
    );
  end if;

  return json_build_object(
    'status', 'OTP_REQUIRED',
    'device_id', p_device_id,
    'trusted', false,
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
  set revoked_at = now(), revoked_reason = 'Dicabut oleh Kasir',
      trusted_at = null, mfa_verified_at = null, mfa_session_id = null
  where id = p_device_id and store_id = v_store_id and revoked_at is null;
  get diagnostics v_revoked = row_count;

  update public.auth_otp_challenges
  set invalidated_at = coalesce(invalidated_at, now())
  where device_id = p_device_id and consumed_at is null and invalidated_at is null;

  return json_build_object(
    'status', case when v_revoked = 1 then 'REVOKED' else 'NOT_FOUND' end,
    'devices', app.active_devices_json(v_store_id)
  );
end;
$$;

-- Logout manual dan sesi yang tidak lagi sah mencabut status trusted device.
create or replace function public.mark_device_logged_out(p_device_id uuid)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid;
  v_updated integer;
begin
  if app.current_user_id() is null then
    raise exception 'AUTH_REQUIRED' using errcode = '42501';
  end if;
  select u.store_id into v_store_id from public.users u where u.id = app.current_user_id();
  if v_store_id is null then
    return json_build_object('status', 'STORE_NOT_READY');
  end if;
  -- Logout hanya boleh mengubah perangkat pemanggil. Jangan biarkan sesi
  -- pending/perangkat keempat mematikan trusted device milik perangkat lain.
  if p_device_id is distinct from app.current_device_id() then
    return json_build_object('status', 'DEVICE_MISMATCH');
  end if;

  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text, 0));
  update public.devices
  set trusted_at = null, mfa_verified_at = null, mfa_session_id = null,
      last_seen_at = now()
  where id = p_device_id and store_id = v_store_id and revoked_at is null
    and (
      mfa_session_id = app.current_session_id()
      or (mfa_verified_at is null and trusted_at is null)
    );
  get diagnostics v_updated = row_count;

  update public.auth_otp_challenges
  set invalidated_at = coalesce(invalidated_at, now())
  where device_id = p_device_id and consumed_at is null and invalidated_at is null;

  return json_build_object(
    'status', case when v_updated = 1 then 'OTP_REQUIRED' else 'DEVICE_NOT_FOUND' end,
    'device_id', p_device_id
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
  v_device public.devices%rowtype;
begin
  if app.current_user_id() is null or v_device_id is null then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  select u.store_id into v_store_id from public.users u where u.id = app.current_user_id();
  select * into v_device
  from public.devices
  where id = v_device_id and store_id = v_store_id;

  if not found or v_device.revoked_at is not null then
    return json_build_object('status', 'DEVICE_INVALID');
  end if;
  if v_device.mfa_verified_at is null or v_device.trusted_at is null then
    return json_build_object('status', 'OTP_REQUIRED', 'device_id', v_device_id);
  end if;
  if app.current_session_id() is null
     or v_device.mfa_session_id is distinct from app.current_session_id() then
    return json_build_object('status', 'OTP_REQUIRED', 'device_id', v_device_id);
  end if;

  update public.devices set last_seen_at = now() where id = v_device_id;
  return json_build_object('status', 'OK', 'server_time', now(), 'trusted', true);
end;
$$;

-- Membuat tantangan OTP. Hanya Edge Function (service role) yang boleh memanggil.
create or replace function public.create_mfa_otp_challenge(
  p_challenge_id uuid,
  p_user_id uuid,
  p_device_id uuid,
  p_session_id uuid,
  p_channel text,
  p_destination_hint text,
  p_code_hmac text,
  p_ttl_seconds integer default 300
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid;
  v_recent public.auth_otp_challenges%rowtype;
  v_retry integer;
  v_count integer;
  v_expires_at timestamptz := now() + make_interval(secs => p_ttl_seconds);
begin
  if p_session_id is null then
    raise exception 'AUTH_SESSION_REQUIRED' using errcode = '42501';
  end if;
  if p_channel not in ('email', 'whatsapp') then
    raise exception 'INVALID_OTP_CHANNEL' using errcode = '22023';
  end if;
  if p_code_hmac !~ '^[0-9a-f]{64}$' then
    raise exception 'INVALID_OTP_HMAC' using errcode = '22023';
  end if;
  if p_ttl_seconds < 180 or p_ttl_seconds > 300 then
    raise exception 'INVALID_OTP_TTL' using errcode = '22023';
  end if;

  select u.store_id into v_store_id
  from public.users u
  join public.devices d on d.store_id = u.store_id
  where u.id = p_user_id and d.id = p_device_id and d.revoked_at is null;
  if v_store_id is null then
    return json_build_object('status', 'DEVICE_NOT_FOUND');
  end if;

  -- Urutan lock selalu toko -> tantangan. Verifikasi, revoke, dan logout
  -- memakai urutan yang sama sehingga tidak saling menunggu melingkar.
  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text, 0));

  select u.store_id into v_store_id
  from public.users u
  join public.devices d on d.store_id = u.store_id
  where u.id = p_user_id and d.id = p_device_id and d.revoked_at is null;
  if v_store_id is null then
    return json_build_object('status', 'DEVICE_NOT_FOUND');
  end if;

  select * into v_recent
  from public.auth_otp_challenges c
  where c.user_id = p_user_id and c.device_id = p_device_id
  order by c.created_at desc
  limit 1;

  -- Cooldown dihitung dari pengiriman terakhir, termasuk jika kode sebelumnya
  -- sudah salah tiga kali/kedaluwarsa. Ini mencegah penyalahgunaan tombol resend.
  if found and v_recent.created_at > now() - interval '60 seconds' then
    v_retry := greatest(1, ceil(extract(epoch from
      (v_recent.created_at + interval '60 seconds' - now())
    ))::integer);
    if v_recent.consumed_at is null
       and v_recent.invalidated_at is null
       and v_recent.expires_at > now()
       and v_recent.auth_session_id = p_session_id then
      -- Kode lama masih aktif: jangan kirim pesan baru dan jangan membuat kode
      -- baru. Klien boleh melanjutkan verifikasi dengan kode yang sudah diterima.
      return json_build_object(
        'status', 'RESEND_COOLDOWN',
        'challenge_id', v_recent.id,
        'expires_at', v_recent.expires_at,
        'resend_after_seconds', v_retry,
        'retry_after_seconds', v_retry,
        'destination_hint', v_recent.destination_hint,
        'challenge_active', true
      );
    end if;
    -- Pengiriman terakhir gagal, kedaluwarsa, sudah dipakai, atau tiga kali
    -- salah. Jangan hidupkan kembali challenge_id yang sudah tidak berlaku.
    return json_build_object(
      'status', 'RESEND_COOLDOWN',
      'resend_after_seconds', v_retry,
      'retry_after_seconds', v_retry,
      'challenge_active', false
    );
  end if;

  select count(*) into v_count
  from public.auth_otp_challenges c
  where c.user_id = p_user_id
    and c.device_id = p_device_id
    and c.created_at > now() - interval '15 minutes';
  if v_count >= 5 then
    select greatest(1, ceil(extract(epoch from
      (min(c.created_at) + interval '15 minutes' - now())
    ))::integer) into v_retry
    from public.auth_otp_challenges c
    where c.user_id = p_user_id
      and c.device_id = p_device_id
      and c.created_at > now() - interval '15 minutes';
    return json_build_object(
      'status', 'RATE_LIMITED',
      'retry_after_seconds', v_retry
    );
  end if;

  update public.auth_otp_challenges
  set invalidated_at = now()
  where user_id = p_user_id and device_id = p_device_id
    and consumed_at is null and invalidated_at is null;

  insert into public.auth_otp_challenges(
    id, user_id, store_id, device_id, auth_session_id, channel,
    destination_hint, code_hmac, expires_at
  ) values (
    p_challenge_id, p_user_id, v_store_id, p_device_id, p_session_id, p_channel,
    left(trim(p_destination_hint), 160), p_code_hmac, v_expires_at
  );

  return json_build_object(
    'status', 'OK',
    'challenge_id', p_challenge_id,
    'expires_at', v_expires_at,
    'resend_after_seconds', 60,
    'destination_hint', left(trim(p_destination_hint), 160)
  );
end;
$$;

create or replace function public.invalidate_mfa_otp_challenge(
  p_challenge_id uuid,
  p_user_id uuid,
  p_device_id uuid
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  update public.auth_otp_challenges
  set invalidated_at = now()
  where id = p_challenge_id and user_id = p_user_id and device_id = p_device_id
    and consumed_at is null and invalidated_at is null;
  return json_build_object('status', 'OK');
end;
$$;

-- Validasi dan konsumsi OTP bersifat atomik: sekali pakai, maksimum tiga salah,
-- kedaluwarsa 3–5 menit, dan baru kemudian perangkat menjadi trusted.
create or replace function public.verify_mfa_otp_challenge(
  p_challenge_id uuid,
  p_user_id uuid,
  p_device_id uuid,
  p_session_id uuid,
  p_code_hmac text
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_challenge public.auth_otp_challenges%rowtype;
  v_device public.devices%rowtype;
  v_store_id uuid;
  v_active_count integer;
  v_attempts integer;
begin
  if p_session_id is null then
    return json_build_object('status', 'AUTH_SESSION_REQUIRED', 'attempts_remaining', 0);
  end if;
  if p_code_hmac is null or p_code_hmac !~ '^[0-9a-f]{64}$' then
    return json_build_object('status', 'INVALID_CODE', 'attempts_remaining', 0);
  end if;

  select c.store_id into v_store_id
  from public.auth_otp_challenges c
  where c.id = p_challenge_id;
  if v_store_id is null then
    return json_build_object('status', 'INVALID_CODE', 'attempts_remaining', 0);
  end if;

  -- Ambil lock toko sebelum lock baris tantangan. Revoke, logout, dan
  -- registrasi memakai urutan yang sama untuk mencegah deadlock.
  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text, 0));

  select * into v_challenge
  from public.auth_otp_challenges
  where id = p_challenge_id
  for update;

  if not found or v_challenge.user_id <> p_user_id
     or v_challenge.device_id <> p_device_id
     or v_challenge.auth_session_id <> p_session_id then
    return json_build_object('status', 'INVALID_CODE', 'attempts_remaining', 0);
  end if;
  if v_challenge.consumed_at is not null then
    return json_build_object('status', 'USED');
  end if;
  if v_challenge.invalidated_at is not null then
    return json_build_object('status', 'INVALIDATED');
  end if;
  if v_challenge.expires_at <= now() then
    update public.auth_otp_challenges set invalidated_at = now() where id = p_challenge_id;
    return json_build_object('status', 'EXPIRED');
  end if;
  if v_challenge.attempts >= v_challenge.max_attempts then
    update public.auth_otp_challenges set invalidated_at = now() where id = p_challenge_id;
    return json_build_object('status', 'TOO_MANY_ATTEMPTS');
  end if;

  if v_challenge.code_hmac <> p_code_hmac then
    update public.auth_otp_challenges
    set attempts = attempts + 1,
        invalidated_at = case when attempts + 1 >= max_attempts then now() else null end
    where id = p_challenge_id
    returning attempts into v_attempts;

    if v_attempts >= v_challenge.max_attempts then
      return json_build_object('status', 'TOO_MANY_ATTEMPTS', 'attempts_remaining', 0);
    end if;
    return json_build_object(
      'status', 'INVALID_CODE',
      'attempts_remaining', v_challenge.max_attempts - v_attempts
    );
  end if;

  -- Baca ulang perangkat setelah lock; jangan memakai snapshot sebelum
  -- revoke/logout yang mungkin baru saja commit.
  select * into v_device
  from public.devices
  where id = p_device_id and store_id = v_store_id
  for update;
  if not found or v_device.revoked_at is not null then
    return json_build_object('status', 'DEVICE_NOT_FOUND');
  end if;

  if v_device.trusted_at is null or v_device.mfa_verified_at is null then
    select count(*) into v_active_count
    from public.devices d
    where d.store_id = v_store_id
      and d.id <> p_device_id
      and d.revoked_at is null
      and d.mfa_verified_at is not null
      and d.trusted_at is not null;
    if v_active_count >= 3 then
      update public.auth_otp_challenges
      set invalidated_at = now()
      where id = p_challenge_id and consumed_at is null and invalidated_at is null;
      return json_build_object(
        'status', 'DEVICE_LIMIT',
        'devices', app.active_devices_json(v_store_id)
      );
    end if;
  end if;

  update public.devices
  set mfa_verified_at = now(), trusted_at = now(),
      mfa_session_id = p_session_id, last_seen_at = now()
  where id = p_device_id;

  update public.auth_otp_challenges
  set consumed_at = now()
  where id = p_challenge_id;

  perform app.write_audit(
    v_challenge.store_id,
    p_user_id,
    p_device_id,
    'MFA_OTP_VERIFIED',
    'devices',
    p_device_id,
    'Verifikasi OTP berhasil; perangkat dipercaya.',
    null,
    jsonb_build_object('channel', v_challenge.channel, 'trusted_at', now()),
    jsonb_build_object('challenge_id', p_challenge_id)
  );

  return json_build_object(
    'status', 'OK',
    'device_id', p_device_id,
    'trusted', true,
    'devices', app.active_devices_json(v_challenge.store_id)
  );
end;
$$;

revoke all on function public.create_mfa_otp_challenge(
  uuid, uuid, uuid, uuid, text, text, text, integer
) from public, anon, authenticated;
revoke all on function public.invalidate_mfa_otp_challenge(uuid, uuid, uuid)
  from public, anon, authenticated;
revoke all on function public.verify_mfa_otp_challenge(uuid, uuid, uuid, uuid, text)
  from public, anon, authenticated;
grant execute on function public.create_mfa_otp_challenge(
  uuid, uuid, uuid, uuid, text, text, text, integer
) to service_role;
grant execute on function public.invalidate_mfa_otp_challenge(uuid, uuid, uuid)
  to service_role;
grant execute on function public.verify_mfa_otp_challenge(uuid, uuid, uuid, uuid, text)
  to service_role;

revoke all on function app.active_devices_json(uuid) from public, anon, authenticated;

revoke all on function public.mark_device_logged_out(uuid) from public, anon;
grant execute on function public.mark_device_logged_out(uuid) to authenticated;

-- Jaga agar fungsi manajemen sesi tidak dapat dipakai tanpa identitas JWT.
revoke all on function public.register_device(uuid, text, text) from public, anon;
revoke all on function public.list_my_devices() from public, anon;
revoke all on function public.revoke_my_device(uuid) from public, anon;
revoke all on function public.touch_my_device() from public, anon;
grant execute on function public.register_device(uuid, text, text) to authenticated;
grant execute on function public.list_my_devices() to authenticated;
grant execute on function public.revoke_my_device(uuid) to authenticated;
grant execute on function public.touch_my_device() to authenticated;
-- Status keamanan P20 harus menghitung perangkat aktif yang sudah verified+trusted,
-- bukan baris perangkat pending yang sedang menunggu OTP.
create or replace function public.get_security_status()
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_without_rls jsonb;
  v_unbalanced integer;
  v_active_devices integer;
  v_audit jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(table_name order by table_name), '[]'::jsonb)
  into v_without_rls
  from (
    select class.relname as table_name
    from pg_class class
    join pg_namespace namespace on namespace.oid = class.relnamespace
    where namespace.nspname = 'public'
      and class.relkind = 'r'
      and class.relrowsecurity = false
  ) tables_without_rls;

  select count(*) into v_unbalanced
  from (
    select journal.id
    from public.journals journal
    join public.journal_lines line on line.journal_id = journal.id
    where journal.store_id = v_store_id and journal.posted_at is not null
    group by journal.id
    having sum(line.debit) <> sum(line.credit)
  ) broken;

  select count(*) into v_active_devices
  from public.devices
  where store_id = v_store_id
    and revoked_at is null
    and mfa_verified_at is not null
    and trusted_at is not null;

  v_audit := public.verify_audit_chain();
  return jsonb_build_object(
    'status', case
      when jsonb_array_length(v_without_rls) = 0
        and v_unbalanced = 0
        and v_active_devices <= 3
        and coalesce((v_audit ->> 'valid')::boolean, false)
      then 'PASS' else 'FAIL' end,
    'tables_without_rls', v_without_rls,
    'unbalanced_journals', v_unbalanced,
    'active_devices', v_active_devices,
    'device_limit_ok', v_active_devices <= 3,
    'audit_chain', v_audit,
    'password_policy', jsonb_build_object('min_length', 10, 'uppercase', true, 'digit', true)
  );
end;
$$;

revoke all on function public.get_security_status() from public, anon;
grant execute on function public.get_security_status() to authenticated;
