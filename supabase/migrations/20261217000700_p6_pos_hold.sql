-- P6: hold/keranjang sementara dan fondasi POS tanpa jurnal atau mutasi stok.

create table if not exists public.held_carts (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  hold_no text not null,
  label text not null default '',
  cashier_id uuid not null references public.users(id) on delete restrict,
  payload jsonb not null check (jsonb_typeof(payload) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, hold_no),
  unique (store_id, id)
);

create index if not exists held_carts_store_updated_idx
  on public.held_carts(store_id, updated_at desc);

alter table public.held_carts enable row level security;

create policy held_carts_tenant_select on public.held_carts
for select to authenticated using (app.can_access_store(store_id));
create policy held_carts_tenant_insert on public.held_carts
for insert to authenticated with check (
  app.can_access_store(store_id) and cashier_id = app.current_user_id()
);
create policy held_carts_tenant_update on public.held_carts
for update to authenticated
using (app.can_access_store(store_id) and cashier_id = app.current_user_id())
with check (app.can_access_store(store_id) and cashier_id = app.current_user_id());
create policy held_carts_tenant_delete on public.held_carts
for delete to authenticated
using (app.can_access_store(store_id) and cashier_id = app.current_user_id());

create or replace function public.create_held_cart(
  p_label text,
  p_payload jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_id uuid;
  v_no text;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_payload is null or jsonb_typeof(p_payload) <> 'object' then
    raise exception 'Payload hold harus berupa objek.' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text || ':hold', 0));
  v_no := 'HOLD-' || to_char(now() at time zone 'Asia/Jakarta', 'YYMMDD') || '-' ||
    lpad((
      select count(*) + 1 from public.held_carts
      where store_id = v_store_id
        and hold_no like 'HOLD-' || to_char(now() at time zone 'Asia/Jakarta', 'YYMMDD') || '-%'
    )::text, 4, '0');

  insert into public.held_carts(store_id, hold_no, label, cashier_id, payload)
  values (
    v_store_id,
    v_no,
    left(trim(coalesce(p_label, '')), 120),
    app.current_user_id(),
    p_payload
  )
  returning id into v_id;

  return jsonb_build_object('status', 'OK', 'id', v_id, 'hold_no', v_no);
end;
$$;

create or replace function public.delete_held_cart(p_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_deleted integer;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  delete from public.held_carts
  where store_id = v_store_id
    and id = p_id
    and cashier_id = app.current_user_id();
  get diagnostics v_deleted = row_count;
  return jsonb_build_object(
    'status', case when v_deleted > 0 then 'OK' else 'NOT_FOUND' end,
    'deleted', v_deleted
  );
end;
$$;

grant select, insert, update, delete on public.held_carts to authenticated;
grant execute on function public.create_held_cart(text, jsonb) to authenticated;
grant execute on function public.delete_held_cart(uuid) to authenticated;