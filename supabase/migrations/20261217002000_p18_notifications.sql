-- P18/M23: Bell Badge, banner 4 detik state, dan log notifikasi terpusat.

-- Policy tenant notifications sudah dibuat generik pada P1; klien hanya
-- boleh membaca/menandai baca, penulisan isi lewat prosedur server.
grant select, update on public.notifications to authenticated;
revoke insert, delete on public.notifications from authenticated;

create or replace function app.emit_notification(
  p_store_id uuid,
  p_category text,
  p_title text,
  p_body text,
  p_payload jsonb default '{}'::jsonb
)
returns uuid
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_id uuid;
begin
  insert into public.notifications(store_id, category, title, body, payload)
  values (
    p_store_id,
    upper(trim(coalesce(p_category, 'SYSTEM'))),
    left(trim(coalesce(p_title, 'Notifikasi')), 160),
    left(trim(coalesce(p_body, '')), 500),
    coalesce(p_payload, '{}'::jsonb)
  )
  returning id into v_id;
  return v_id;
end;
$$;
revoke all on function app.emit_notification(uuid, text, text, text, jsonb) from public, anon, authenticated;

create or replace function public.create_notification(
  p_category text,
  p_title text,
  p_body text,
  p_payload jsonb default '{}'::jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if nullif(trim(coalesce(p_category, '')), '') is null
     or nullif(trim(coalesce(p_title, '')), '') is null then
    raise exception 'Kategori dan judul notifikasi wajib diisi.' using errcode = '22023';
  end if;
  v_id := app.emit_notification(v_store_id, p_category, p_title, p_body, p_payload);
  return jsonb_build_object('status', 'OK', 'id', v_id);
end;
$$;

create or replace function public.get_notifications(
  p_limit integer default 50,
  p_before timestamptz default null,
  p_unread_only boolean default false,
  p_since timestamptz default null
)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_limit integer := greatest(1, least(coalesce(p_limit, 50), 200));
  v_rows jsonb;
  v_unread integer;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select count(*) into v_unread
  from public.notifications
  where store_id = v_store_id and is_read = false;
  select coalesce(jsonb_agg(jsonb_build_object(
    'id', item.id,
    'category', item.category,
    'title', item.title,
    'body', item.body,
    'payload', item.payload,
    'is_read', item.is_read,
    'read_at', item.read_at,
    'created_at', item.created_at
  ) order by item.created_at desc), '[]'::jsonb)
  into v_rows
  from (
    select *
    from public.notifications
    where store_id = v_store_id
      and (p_before is null or created_at < p_before)
      and (p_since is null or created_at > p_since)
      and (coalesce(p_unread_only, false) = false or is_read = false)
    order by created_at desc
    limit v_limit
  ) item;
  return jsonb_build_object(
    'rows', v_rows,
    'unread_count', v_unread,
    'badge', case when v_unread > 99 then '99+' else v_unread::text end,
    'server_time', now()
  );
end;
$$;

create or replace function public.mark_notification_read(p_notification_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_count integer;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  update public.notifications
    set is_read = true, read_at = now()
  where id = p_notification_id
    and store_id = v_store_id
    and is_read = false;
  get diagnostics v_count = row_count;
  return jsonb_build_object('status', 'OK', 'marked', v_count);
end;
$$;

create or replace function public.mark_all_notifications_read()
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_count integer;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  update public.notifications
    set is_read = true, read_at = now()
  where store_id = v_store_id and is_read = false;
  get diagnostics v_count = row_count;
  return jsonb_build_object('status', 'OK', 'marked', v_count, 'unread_count', 0, 'badge', '0');
end;
$$;

create or replace function app.notify_sale() returns trigger
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  perform app.emit_notification(
    new.store_id,
    'SALE',
    'Penjualan ' || new.payment_status,
    'Nota ' || new.sale_no || ' · total ' || new.total::text,
    jsonb_build_object('sale_id', new.id, 'sale_no', new.sale_no, 'payment_status', new.payment_status)
  );
  return new;
end;
$$;
drop trigger if exists sales_notification on public.sales;
create trigger sales_notification
after insert on public.sales
for each row execute function app.notify_sale();

create or replace function app.notify_purchase() returns trigger
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  perform app.emit_notification(
    new.store_id,
    'PURCHASE',
    'Pembelian/restok baru',
    'Nota ' || new.purchase_no || ' · total ' || new.total::text,
    jsonb_build_object('purchase_id', new.id, 'purchase_no', new.purchase_no)
  );
  return new;
end;
$$;
drop trigger if exists purchases_notification on public.purchases;
create trigger purchases_notification
after insert on public.purchases
for each row execute function app.notify_purchase();

create or replace function app.notify_installment() returns trigger
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  perform app.emit_notification(
    new.store_id,
    'INSTALLMENT',
    'Cicilan diterima',
    'Cicilan ' || new.installment_no || ' · ' || new.amount::text || ' · Hutang → Lancar',
    jsonb_build_object('installment_id', new.id, 'receivable_id', new.receivable_id)
  );
  return new;
end;
$$;
drop trigger if exists installments_notification on public.installments;
create trigger installments_notification
after insert on public.installments
for each row execute function app.notify_installment();

create or replace function app.notify_rotation() returns trigger
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if new.status = 'COMPLETED' and old.status is distinct from new.status then
    perform app.emit_notification(
      new.store_id,
      'ROTATION',
      'Rotasi Drive selesai',
      new.files_deleted::text || ' file · ' || new.bytes_freed::text || ' byte lega',
      jsonb_build_object('run_id', new.id, 'fiscal_year', new.fiscal_year)
    );
  end if;
  return new;
end;
$$;
drop trigger if exists rotation_notification on public.rotation_runs;
create trigger rotation_notification
after update on public.rotation_runs
for each row execute function app.notify_rotation();

create or replace function app.notify_cleaner() returns trigger
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  perform app.emit_notification(
    new.store_id,
    'CLEANER',
    'Pembersih cache selesai',
    new.files_deleted::text || ' file · ' || new.bytes_freed::text || ' byte',
    jsonb_build_object('run_id', new.id, 'status', new.status)
  );
  return new;
end;
$$;
drop trigger if exists cleaner_notification on public.maintenance_runs;
create trigger cleaner_notification
after insert on public.maintenance_runs
for each row execute function app.notify_cleaner();

grant execute on function public.create_notification(text, text, text, jsonb) to authenticated;
grant execute on function public.get_notifications(integer, timestamptz, boolean, timestamptz) to authenticated;
grant execute on function public.mark_notification_read(uuid) to authenticated;
grant execute on function public.mark_all_notifications_read() to authenticated;