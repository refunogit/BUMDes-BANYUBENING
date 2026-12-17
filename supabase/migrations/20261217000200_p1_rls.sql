-- P1: fungsi identitas, RLS akun+perangkat, dan hak akses minimum.

create or replace function app.current_device_id()
returns uuid
language plpgsql
stable
as $$
declare
  raw_headers text;
  raw_device text;
begin
  raw_headers := current_setting('request.headers', true);
  if raw_headers is null or raw_headers = '' then
    return null;
  end if;
  raw_device := raw_headers::jsonb ->> 'x-device-id';
  if raw_device is null or raw_device = '' then
    return null;
  end if;
  return raw_device::uuid;
exception
  when invalid_text_representation then
    return null;
end;
$$;

create or replace function app.current_store_id()
returns uuid
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select u.store_id
  from public.users u
  where u.id = app.current_user_id();
$$;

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
  );
$$;

create or replace function app.can_access_store(target_store_id uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select target_store_id is not null
    and app.current_store_id() = target_store_id
    and app.is_active_device();
$$;

create or replace function app.owns_store(target_store_id uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.stores s
    where s.id = target_store_id
      and s.owner_user_id = app.current_user_id()
      and s.deleted_at is null
  );
$$;

create or replace function public.app_health()
returns json
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select json_build_object(
    'status', 'ok',
    'server_time', now(),
    'server_wib_time', timezone('Asia/Jakarta', now()),
    'architecture', 'online-single-source'
  );
$$;

revoke all on function public.app_health() from public;
grant execute on function public.app_health() to anon, authenticated;

grant usage on schema app to authenticated;
grant execute on function app.current_user_id() to authenticated;
grant execute on function app.current_device_id() to authenticated;
grant execute on function app.current_store_id() to authenticated;
grant execute on function app.is_active_device() to authenticated;
grant execute on function app.can_access_store(uuid) to authenticated;
grant execute on function app.owns_store(uuid) to authenticated;

-- ---------------------------------------------------------------------------
-- Aktifkan RLS pada seluruh tabel tenant.
-- ---------------------------------------------------------------------------
alter table public.stores enable row level security;
alter table public.users enable row level security;
alter table public.profiles enable row level security;
alter table public.devices enable row level security;
alter table public.workspace_state enable row level security;
alter table public.drafts enable row level security;
alter table public.coa_accounts enable row level security;
alter table public.periods enable row level security;
alter table public.journals enable row level security;
alter table public.journal_lines enable row level security;
alter table public.year_summaries enable row level security;
alter table public.products enable row level security;
alter table public.product_units enable row level security;
alter table public.product_price_history enable row level security;
alter table public.purchases enable row level security;
alter table public.purchase_items enable row level security;
alter table public.stock_moves enable row level security;
alter table public.opnames enable row level security;
alter table public.opname_items enable row level security;
alter table public.sales enable row level security;
alter table public.sale_items enable row level security;
alter table public.sale_payments enable row level security;
alter table public.returns enable row level security;
alter table public.return_items enable row level security;
alter table public.receivables enable row level security;
alter table public.installments enable row level security;
alter table public.cash_transactions enable row level security;
alter table public.gopay_reconciliations enable row level security;
alter table public.assets enable row level security;
alter table public.depreciation_entries enable row level security;
alter table public.employees enable row level security;
alter table public.payrolls enable row level security;
alter table public.tax_months enable row level security;
alter table public.pades_months enable row level security;
alter table public.drive_files enable row level security;
alter table public.rotation_runs enable row level security;
alter table public.closing_runs enable row level security;
alter table public.notifications enable row level security;
alter table public.text_templates enable row level security;
alter table public.audit_log enable row level security;

-- Bootstrap toko hanya boleh membuat toko atas nama identitas JWT sendiri.
create policy stores_bootstrap_insert on public.stores
for insert to authenticated
with check (owner_user_id = app.current_user_id());

create policy stores_member_select on public.stores
for select to authenticated
using (owner_user_id = app.current_user_id() or app.can_access_store(id));

create policy stores_member_update on public.stores
for update to authenticated
using (app.can_access_store(id))
with check (app.can_access_store(id));

-- Satu baris users per auth user dan satu users per toko ditegakkan UNIQUE.
create policy users_bootstrap_insert on public.users
for insert to authenticated
with check (id = app.current_user_id());

create policy users_self_or_device_select on public.users
for select to authenticated
using (id = app.current_user_id() or app.can_access_store(store_id));

create policy users_self_update on public.users
for update to authenticated
using (id = app.current_user_id())
with check (id = app.current_user_id());

-- Perangkat hanya dapat didaftarkan/dicabut lewat prosedur server P2.
create policy devices_active_device_select on public.devices
for select to authenticated
using (app.can_access_store(store_id));

-- Tabel tenant standar: akun toko + device aktif untuk setiap operasi.
do $$
declare
  table_name text;
begin
  foreach table_name in array array[
    'profiles', 'coa_accounts', 'periods', 'journals', 'year_summaries',
    'products', 'product_units', 'product_price_history', 'purchases',
    'purchase_items', 'opnames', 'opname_items', 'sales', 'sale_payments',
    'returns', 'return_items', 'receivables', 'cash_transactions',
    'gopay_reconciliations', 'assets', 'depreciation_entries', 'employees',
    'payrolls', 'tax_months', 'pades_months', 'drive_files', 'rotation_runs',
    'closing_runs', 'notifications', 'text_templates'
  ]
  loop
    execute format(
      'create policy %I on public.%I for select to authenticated using (app.can_access_store(store_id))',
      table_name || '_tenant_select', table_name
    );
    execute format(
      'create policy %I on public.%I for insert to authenticated with check (app.can_access_store(store_id))',
      table_name || '_tenant_insert', table_name
    );
    execute format(
      'create policy %I on public.%I for update to authenticated using (app.can_access_store(store_id)) with check (app.can_access_store(store_id))',
      table_name || '_tenant_update', table_name
    );
  end loop;
end;
$$;

-- Draf dan workspace dapat dihapus hanya oleh perangkat aktif pemilik toko.
create policy workspace_tenant_select on public.workspace_state
for select to authenticated using (app.can_access_store(store_id));
create policy workspace_tenant_insert on public.workspace_state
for insert to authenticated with check (app.can_access_store(store_id));
create policy workspace_tenant_update on public.workspace_state
for update to authenticated using (app.can_access_store(store_id))
with check (app.can_access_store(store_id));
create policy workspace_tenant_delete on public.workspace_state
for delete to authenticated using (app.can_access_store(store_id));

create policy drafts_tenant_select on public.drafts
for select to authenticated using (app.can_access_store(store_id));
create policy drafts_tenant_insert on public.drafts
for insert to authenticated with check (app.can_access_store(store_id));
create policy drafts_tenant_update on public.drafts
for update to authenticated using (app.can_access_store(store_id))
with check (app.can_access_store(store_id));
create policy drafts_tenant_delete on public.drafts
for delete to authenticated using (app.can_access_store(store_id));

-- Buku besar dan jejak transaksi append-only: tidak ada policy UPDATE/DELETE.
create policy journal_lines_tenant_select on public.journal_lines
for select to authenticated using (app.can_access_store(store_id));
create policy journal_lines_tenant_insert on public.journal_lines
for insert to authenticated with check (app.can_access_store(store_id));

create policy stock_moves_tenant_select on public.stock_moves
for select to authenticated using (app.can_access_store(store_id));
create policy stock_moves_tenant_insert on public.stock_moves
for insert to authenticated with check (app.can_access_store(store_id));

create policy sale_items_tenant_select on public.sale_items
for select to authenticated using (app.can_access_store(store_id));
create policy sale_items_tenant_insert on public.sale_items
for insert to authenticated with check (app.can_access_store(store_id));

create policy installments_tenant_select on public.installments
for select to authenticated using (app.can_access_store(store_id));
create policy installments_tenant_insert on public.installments
for insert to authenticated with check (app.can_access_store(store_id));

-- Audit hanya dapat dibaca klien; penulisan dilakukan prosedur server P5+.
create policy audit_log_tenant_select on public.audit_log
for select to authenticated using (app.can_access_store(store_id));

-- ---------------------------------------------------------------------------
-- Grants eksplisit: anon tidak mendapat akses tabel, authenticated dibatasi RLS.
-- ---------------------------------------------------------------------------
revoke all on all tables in schema public from anon;
revoke all on all tables in schema public from authenticated;
revoke all on all sequences in schema public from anon;
revoke all on all sequences in schema public from authenticated;

grant select, insert, update on all tables in schema public to authenticated;
revoke update, delete on public.journal_lines from authenticated;
revoke update, delete on public.stock_moves from authenticated;
revoke update, delete on public.sale_items from authenticated;
revoke update, delete on public.installments from authenticated;
revoke insert, update, delete on public.audit_log from authenticated;
revoke insert, update, delete on public.devices from authenticated;

grant delete on public.drafts to authenticated;
grant delete on public.workspace_state to authenticated;
