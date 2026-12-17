-- P3: Hot Exit, version counter anti-overwrite, dan workspace lintas perangkat.

alter table public.drafts
  add column if not exists official_reference text;

create or replace function app.draft_json(target_draft_id uuid)
returns jsonb
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select jsonb_build_object(
    'id', d.id,
    'store_id', d.store_id,
    'device_id', d.device_id,
    'draft_type', d.draft_type,
    'title', d.title,
    'payload', d.payload,
    'version', d.version,
    'last_local_revision', d.last_local_revision,
    'is_active', d.is_active,
    'updated_at', d.updated_at,
    'posted_at', d.posted_at,
    'discarded_at', d.discarded_at,
    'official_reference', d.official_reference
  )
  from public.drafts d
  where d.id = target_draft_id;
$$;

create or replace function public.save_draft(
  p_draft_id uuid,
  p_draft_type text,
  p_title text,
  p_payload jsonb,
  p_expected_version integer,
  p_local_revision bigint default 0
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_device_id uuid := app.current_device_id();
  v_existing public.drafts%rowtype;
begin
  if not app.can_access_store(v_store_id) or v_device_id is null then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  if p_draft_id is null or length(trim(p_draft_type)) < 1 then
    raise exception 'INVALID_DRAFT' using errcode = '22023';
  end if;
  if p_payload is null or jsonb_typeof(p_payload) <> 'object' then
    raise exception 'INVALID_DRAFT_PAYLOAD' using errcode = '22023';
  end if;
  if p_expected_version < 0 or p_local_revision < 0 then
    raise exception 'INVALID_DRAFT_VERSION' using errcode = '22023';
  end if;

  select * into v_existing
  from public.drafts d
  where d.id = p_draft_id
  for update;

  if found then
    if v_existing.store_id <> v_store_id then
      return json_build_object('status', 'CONFLICT', 'reason', 'STORE_MISMATCH');
    end if;
    if v_existing.posted_at is not null then
      return json_build_object(
        'status', 'ALREADY_POSTED',
        'draft', app.draft_json(p_draft_id)
      );
    end if;
    if v_existing.version <> p_expected_version then
      return json_build_object(
        'status', 'CONFLICT',
        'reason', 'VERSION_MISMATCH',
        'draft', app.draft_json(p_draft_id)
      );
    end if;

    update public.drafts
    set device_id = v_device_id,
        draft_type = trim(p_draft_type),
        title = coalesce(p_title, ''),
        payload = p_payload,
        version = version + 1,
        last_local_revision = p_local_revision,
        is_active = true,
        discarded_at = null
    where id = p_draft_id;
  else
    if p_expected_version <> 0 then
      return json_build_object('status', 'CONFLICT', 'reason', 'DRAFT_NOT_FOUND');
    end if;
    insert into public.drafts(
      id, store_id, device_id, draft_type, title, payload,
      version, last_local_revision
    ) values (
      p_draft_id, v_store_id, v_device_id, trim(p_draft_type), coalesce(p_title, ''),
      p_payload, 1, p_local_revision
    );
  end if;

  return json_build_object('status', 'OK', 'draft', app.draft_json(p_draft_id));
end;
$$;

create or replace function public.save_workspace_state(
  p_active_page text,
  p_active_draft_id uuid,
  p_tabs jsonb,
  p_focus_state jsonb,
  p_cursor_state jsonb
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_device_id uuid := app.current_device_id();
begin
  if not app.can_access_store(v_store_id) or v_device_id is null then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  if p_active_page is null or length(trim(p_active_page)) < 1 then
    raise exception 'INVALID_WORKSPACE' using errcode = '22023';
  end if;
  if jsonb_typeof(coalesce(p_tabs, '[]'::jsonb)) <> 'array'
     or jsonb_typeof(coalesce(p_focus_state, '{}'::jsonb)) <> 'object'
     or jsonb_typeof(coalesce(p_cursor_state, '{}'::jsonb)) <> 'object' then
    raise exception 'INVALID_WORKSPACE_PAYLOAD' using errcode = '22023';
  end if;

  insert into public.workspace_state(
    store_id, device_id, active_page, active_draft_id, tabs, focus_state, cursor_state
  ) values (
    v_store_id, v_device_id, trim(p_active_page), p_active_draft_id,
    coalesce(p_tabs, '[]'::jsonb), coalesce(p_focus_state, '{}'::jsonb),
    coalesce(p_cursor_state, '{}'::jsonb)
  )
  on conflict (store_id, device_id) do update
  set active_page = excluded.active_page,
      active_draft_id = excluded.active_draft_id,
      tabs = excluded.tabs,
      focus_state = excluded.focus_state,
      cursor_state = excluded.cursor_state,
      updated_at = now();

  return json_build_object('status', 'OK', 'server_time', now());
end;
$$;

-- Hanya prosedur transaksi resmi yang boleh menandai draf sebagai posted.
create or replace function app.finalize_draft(
  p_draft_id uuid,
  p_official_reference text
)
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  update public.drafts
  set posted_at = now(),
      official_reference = p_official_reference,
      is_active = false
  where id = p_draft_id and posted_at is null;
end;
$$;

create or replace function public.delete_draft_after_post(p_draft_id uuid)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_draft public.drafts%rowtype;
begin
  if not app.can_access_store(v_store_id) then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  select * into v_draft from public.drafts where id = p_draft_id for update;
  if not found or v_draft.store_id <> v_store_id then
    return json_build_object('status', 'NOT_FOUND');
  end if;
  if v_draft.posted_at is null then
    return json_build_object('status', 'POST_REQUIRED');
  end if;
  delete from public.drafts where id = p_draft_id;
  return json_build_object('status', 'OK');
end;
$$;

create or replace function public.discard_draft(p_draft_id uuid, p_reason text default '')
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_updated integer;
begin
  if not app.can_access_store(v_store_id) then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  update public.drafts
  set is_active = false,
      discarded_at = now(),
      title = case when length(trim(p_reason)) > 0 then title || ' [DIBATALKAN]' else title end
  where id = p_draft_id and store_id = v_store_id and posted_at is null;
  get diagnostics v_updated = row_count;
  return json_build_object('status', case when v_updated = 1 then 'OK' else 'NOT_FOUND' end);
end;
$$;

revoke all on function app.draft_json(uuid) from public;
revoke all on function app.finalize_draft(uuid, text) from public;
revoke all on function public.save_draft(uuid, text, text, jsonb, integer, bigint) from public;
revoke all on function public.save_workspace_state(text, uuid, jsonb, jsonb, jsonb) from public;
revoke all on function public.delete_draft_after_post(uuid) from public;
revoke all on function public.discard_draft(uuid, text) from public;

grant execute on function public.save_draft(uuid, text, text, jsonb, integer, bigint) to authenticated;
grant execute on function public.save_workspace_state(text, uuid, jsonb, jsonb, jsonb) to authenticated;
grant execute on function public.delete_draft_after_post(uuid) to authenticated;
grant execute on function public.discard_draft(uuid, text) to authenticated;

-- Klien tidak boleh DELETE draf langsung; penghapusan hanya lewat jalur resmi di atas.
drop policy if exists drafts_tenant_delete on public.drafts;
revoke delete on public.drafts from authenticated;
