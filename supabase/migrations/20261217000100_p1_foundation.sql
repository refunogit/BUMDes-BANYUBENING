-- P1: fondasi skema online BUMDes Banyu Bening.
-- Supabase/Postgres adalah sumber kebenaran. RLS dan fungsi identitas perangkat
-- berada pada migration pendamping 20261217000200_p1_rls.sql.

-- PostgreSQL 15+/Supabase menyediakan gen_random_uuid() secara bawaan.
-- Tidak bergantung pada extension agar migration dapat diuji pada Postgres polos.

create schema if not exists app;

-- ---------------------------------------------------------------------------
-- Utilitas umum
-- ---------------------------------------------------------------------------
create or replace function app.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create or replace function app.current_user_id()
returns uuid
language sql
stable
as $$
  select auth.uid();
$$;

-- ---------------------------------------------------------------------------
-- Identitas toko, akun tunggal, profil, perangkat, draf, dan workspace
-- ---------------------------------------------------------------------------
create table public.stores (
  id uuid primary key default gen_random_uuid(),
  owner_user_id uuid not null unique references auth.users(id) on delete restrict,
  name text not null check (length(trim(name)) between 2 and 160),
  address text not null default '',
  phone text not null default '',
  email text not null default '',
  training_mode boolean not null default false,
  idle_lock_minutes integer not null default 15 check (idle_lock_minutes >= 1),
  qris_enabled boolean not null default false,
  qris_image_path text,
  deposit_notification_threshold numeric(18,2) not null default 50000 check (deposit_notification_threshold >= 0),
  tax_rate numeric(9,6) not null default 0.005000 check (tax_rate >= 0),
  pades_tier_1_rate numeric(9,6) not null default 0.010000 check (pades_tier_1_rate >= 0),
  pades_tier_2_rate numeric(9,6) not null default 0.100000 check (pades_tier_2_rate >= 0),
  pades_threshold numeric(18,2) not null default 4000000 check (pades_threshold >= 0),
  settings_version integer not null default 1 check (settings_version > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz
);

create table public.users (
  id uuid primary key references auth.users(id) on delete cascade,
  store_id uuid not null unique references public.stores(id) on delete restrict,
  display_name text not null check (length(trim(display_name)) between 1 and 120),
  email text not null,
  role text not null default 'Kasir' check (role = 'Kasir'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.profiles (
  store_id uuid primary key references public.stores(id) on delete restrict,
  entity_name text not null,
  address text not null default '',
  phone text not null default '',
  email text not null default '',
  signature_place text not null default '',
  chairperson_name text not null default '',
  logo_drive_file_id uuid,
  logo_checksum text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.devices (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  computer_name text not null check (length(trim(computer_name)) between 1 and 120),
  device_label text not null default '',
  registered_at timestamptz not null default now(),
  last_seen_at timestamptz not null default now(),
  revoked_at timestamptz,
  revoked_reason text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create unique index devices_one_active_id_per_store_idx
  on public.devices(store_id, id)
  where revoked_at is null;
create index devices_store_active_idx on public.devices(store_id, revoked_at, last_seen_at desc);

create table public.workspace_state (
  store_id uuid not null references public.stores(id) on delete restrict,
  device_id uuid not null references public.devices(id) on delete cascade,
  active_page text not null default 'cashier',
  active_draft_id uuid,
  tabs jsonb not null default '[]'::jsonb check (jsonb_typeof(tabs) = 'array'),
  focus_state jsonb not null default '{}'::jsonb check (jsonb_typeof(focus_state) = 'object'),
  cursor_state jsonb not null default '{}'::jsonb check (jsonb_typeof(cursor_state) = 'object'),
  updated_at timestamptz not null default now(),
  primary key (store_id, device_id)
);

create table public.drafts (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  device_id uuid not null references public.devices(id) on delete restrict,
  draft_type text not null check (length(trim(draft_type)) between 1 and 80),
  title text not null default '',
  payload jsonb not null default '{}'::jsonb check (jsonb_typeof(payload) = 'object'),
  version integer not null default 1 check (version > 0),
  last_local_revision bigint not null default 0 check (last_local_revision >= 0),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  posted_at timestamptz,
  discarded_at timestamptz
);

create index drafts_store_active_updated_idx on public.drafts(store_id, is_active, updated_at desc);
create index drafts_device_idx on public.drafts(store_id, device_id, updated_at desc);

alter table public.workspace_state
  add constraint workspace_active_draft_fk
  foreign key (active_draft_id) references public.drafts(id) on delete set null;

-- ---------------------------------------------------------------------------
-- COA, periode, jurnal, dan ringkasan tahun terkompaksi
-- ---------------------------------------------------------------------------
create table public.coa_accounts (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  code text not null check (code ~ '^[1-9]-[0-9]{3}$'),
  name text not null check (length(trim(name)) between 1 and 160),
  account_type text not null check (account_type in ('ASSET', 'LIABILITY', 'EQUITY', 'REVENUE', 'EXPENSE')),
  normal_balance text not null check (normal_balance in ('DEBIT', 'CREDIT')),
  parent_id uuid references public.coa_accounts(id) on delete restrict,
  is_system boolean not null default false,
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  unique (store_id, code),
  unique (store_id, id)
);

create index coa_accounts_store_type_idx on public.coa_accounts(store_id, account_type, code);

create table public.periods (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  period_type text not null check (period_type in ('MONTH', 'YEAR')),
  year integer not null check (year between 2000 and 2200),
  month integer check (month between 1 and 12),
  starts_on date not null,
  ends_on date not null,
  status text not null default 'OPEN' check (status in ('OPEN', 'GRACE', 'CLOSED')),
  grace_until timestamptz,
  locked_at timestamptz,
  reopened_at timestamptz,
  reopen_reason text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (ends_on >= starts_on),
  check (
    (period_type = 'MONTH' and month is not null)
    or (period_type = 'YEAR' and month is null)
  ),
  unique (store_id, id)
);

create unique index periods_store_month_unique_idx
  on public.periods(store_id, year, month)
  where period_type = 'MONTH';
create unique index periods_store_year_unique_idx
  on public.periods(store_id, year)
  where period_type = 'YEAR';

create table public.journals (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  period_id uuid not null,
  journal_no text not null,
  source_type text not null,
  source_id uuid,
  description text not null default '',
  reason text,
  posted_at timestamptz,
  created_by uuid references public.users(id) on delete restrict,
  reversal_of uuid references public.journals(id) on delete restrict,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, journal_no),
  unique (store_id, id),
  foreign key (store_id, period_id) references public.periods(store_id, id) on delete restrict
);

create index journals_store_posted_idx on public.journals(store_id, posted_at desc);
create index journals_source_idx on public.journals(store_id, source_type, source_id);

create table public.journal_lines (
  id uuid primary key default gen_random_uuid(),
  journal_id uuid not null,
  store_id uuid not null references public.stores(id) on delete restrict,
  account_id uuid not null,
  line_no integer not null check (line_no > 0),
  description text not null default '',
  debit numeric(18,2) not null default 0 check (debit >= 0),
  credit numeric(18,2) not null default 0 check (credit >= 0),
  created_at timestamptz not null default now(),
  check ((debit > 0 and credit = 0) or (credit > 0 and debit = 0)),
  unique (journal_id, line_no),
  foreign key (store_id, journal_id) references public.journals(store_id, id) on delete restrict,
  foreign key (store_id, account_id) references public.coa_accounts(store_id, id) on delete restrict
);

create index journal_lines_account_idx on public.journal_lines(store_id, account_id, journal_id);

create table public.year_summaries (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  fiscal_year integer not null check (fiscal_year between 2000 and 2200),
  account_id uuid not null,
  opening_balance numeric(18,2) not null default 0,
  debit_total numeric(18,2) not null default 0 check (debit_total >= 0),
  credit_total numeric(18,2) not null default 0 check (credit_total >= 0),
  closing_balance numeric(18,2) not null default 0,
  archive_drive_file_id uuid,
  verified_at timestamptz,
  created_at timestamptz not null default now(),
  unique (store_id, fiscal_year, account_id),
  foreign key (store_id, account_id) references public.coa_accounts(store_id, id) on delete restrict
);

-- ---------------------------------------------------------------------------
-- Produk, pembelian, persediaan, dan opname
-- ---------------------------------------------------------------------------
create table public.products (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  code text not null,
  barcode text,
  name text not null check (length(trim(name)) between 1 and 200),
  category text not null default 'UMUM',
  product_kind text not null default 'STOCK' check (
    product_kind in ('STOCK', 'SERVICE', 'DIGITAL', 'PPOB', 'BANNER', 'PLN_PRABAYAR', 'PLN_PASCABAYAR',
                     'PULSA', 'PAKET_DATA', 'EWALLET')
  ),
  base_unit text not null default 'pcs',
  is_stocked boolean not null default true,
  minimum_stock numeric(18,3) not null default 2 check (minimum_stock >= 0),
  sale_price numeric(18,2) not null default 0 check (sale_price >= 0),
  moving_average_cost numeric(18,6) not null default 0 check (moving_average_cost >= 0),
  default_margin numeric(18,2) not null default 0 check (default_margin >= 0),
  special_config jsonb not null default '{}'::jsonb check (jsonb_typeof(special_config) = 'object'),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  unique (store_id, code),
  unique (store_id, id)
);

create unique index products_store_barcode_unique_idx
  on public.products(store_id, barcode)
  where barcode is not null and deleted_at is null;
create index products_store_search_idx on public.products(store_id, is_active, category, name);

create table public.product_units (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null,
  unit_name text not null,
  conversion_to_base numeric(18,6) not null check (conversion_to_base > 0),
  sale_price numeric(18,2) check (sale_price is null or sale_price >= 0),
  is_base boolean not null default false,
  created_at timestamptz not null default now(),
  unique (product_id, unit_name),
  foreign key (store_id, product_id) references public.products(store_id, id) on delete restrict
);

create table public.product_price_history (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null,
  old_price numeric(18,2),
  new_price numeric(18,2) not null check (new_price >= 0),
  old_cost numeric(18,6),
  new_cost numeric(18,6),
  reason text,
  changed_by uuid references public.users(id) on delete restrict,
  changed_at timestamptz not null default now(),
  foreign key (store_id, product_id) references public.products(store_id, id) on delete restrict
);

create table public.purchases (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  purchase_no text not null,
  purchased_at timestamptz not null default now(),
  payment_account_code text not null check (payment_account_code in ('1-100', '1-101', '1-105')),
  total numeric(18,2) not null default 0 check (total >= 0),
  note_drive_file_id uuid,
  journal_id uuid,
  status text not null default 'POSTED' check (status in ('POSTED', 'VOID')),
  created_by uuid references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  voided_at timestamptz,
  void_reason text,
  unique (store_id, purchase_no),
  unique (store_id, id)
);

create table public.purchase_items (
  id uuid primary key default gen_random_uuid(),
  purchase_id uuid not null,
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null,
  line_no integer not null check (line_no > 0),
  quantity numeric(18,3) not null check (quantity > 0),
  unit_cost numeric(18,6) not null check (unit_cost >= 0),
  line_total numeric(18,2) not null check (line_total >= 0),
  cost_before numeric(18,6) not null default 0,
  cost_after numeric(18,6) not null default 0,
  unique (purchase_id, line_no),
  foreign key (store_id, purchase_id) references public.purchases(store_id, id) on delete restrict,
  foreign key (store_id, product_id) references public.products(store_id, id) on delete restrict
);

create table public.stock_moves (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null,
  move_type text not null check (
    move_type in ('OPENING', 'PURCHASE', 'SALE', 'SALE_RETURN', 'PURCHASE_VOID', 'SALE_VOID',
                  'OPNAME_IN', 'OPNAME_OUT', 'ADJUSTMENT', 'PAPER_CONSUMPTION')
  ),
  quantity_delta numeric(18,3) not null check (quantity_delta <> 0),
  unit_cost numeric(18,6) not null default 0 check (unit_cost >= 0),
  value_delta numeric(18,2) not null default 0,
  reference_type text not null,
  reference_id uuid,
  note text not null default '',
  occurred_at timestamptz not null default now(),
  created_by uuid references public.users(id) on delete restrict,
  foreign key (store_id, product_id) references public.products(store_id, id) on delete restrict
);

create index stock_moves_product_time_idx on public.stock_moves(store_id, product_id, occurred_at, id);

create table public.opnames (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  opname_no text not null,
  opname_type text not null check (opname_type in ('DAILY', 'MONTH_START', 'AD_HOC')),
  opname_date date not null,
  status text not null default 'DRAFT' check (status in ('DRAFT', 'POSTED')),
  reason text,
  news_drive_file_id uuid,
  journal_id uuid,
  created_by uuid references public.users(id) on delete restrict,
  posted_at timestamptz,
  created_at timestamptz not null default now(),
  unique (store_id, opname_no)
);

create table public.opname_items (
  id uuid primary key default gen_random_uuid(),
  opname_id uuid not null references public.opnames(id) on delete restrict,
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid not null,
  system_quantity numeric(18,3) not null,
  physical_quantity numeric(18,3) not null check (physical_quantity >= 0),
  difference_quantity numeric(18,3) generated always as (physical_quantity - system_quantity) stored,
  unit_cost numeric(18,6) not null default 0 check (unit_cost >= 0),
  difference_value numeric(18,2) not null default 0,
  reason text,
  unique (opname_id, product_id),
  foreign key (store_id, product_id) references public.products(store_id, id) on delete restrict
);

-- ---------------------------------------------------------------------------
-- Penjualan, pembayaran, retur, piutang, dan cicilan
-- ---------------------------------------------------------------------------
create table public.sales (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  sale_no text not null,
  sold_at timestamptz not null default now(),
  cashier_id uuid not null references public.users(id) on delete restrict,
  customer_name text,
  status text not null default 'POSTED' check (status in ('POSTED', 'VOID')),
  payment_status text not null check (payment_status in ('LUNAS', 'SEBAGIAN', 'HUTANG')),
  subtotal numeric(18,2) not null default 0 check (subtotal >= 0),
  discount_total numeric(18,2) not null default 0 check (discount_total >= 0),
  total numeric(18,2) not null default 0 check (total >= 0),
  paid_amount numeric(18,2) not null default 0 check (paid_amount >= 0),
  change_amount numeric(18,2) not null default 0 check (change_amount >= 0),
  receivable_amount numeric(18,2) not null default 0 check (receivable_amount >= 0),
  discount_reason text,
  discount_audit jsonb not null default '{}'::jsonb check (jsonb_typeof(discount_audit) = 'object'),
  note text not null default '',
  journal_id uuid,
  voided_at timestamptz,
  void_reason text,
  void_approval_by uuid references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, sale_no),
  unique (store_id, id),
  check (total = subtotal - discount_total),
  check (paid_amount + receivable_amount = total + change_amount)
);

create index sales_store_time_idx on public.sales(store_id, sold_at desc);
create index sales_store_payment_status_idx on public.sales(store_id, payment_status, sold_at desc);

create table public.sale_items (
  id uuid primary key default gen_random_uuid(),
  sale_id uuid not null,
  store_id uuid not null references public.stores(id) on delete restrict,
  product_id uuid,
  line_no integer not null check (line_no > 0),
  product_code text not null,
  product_name text not null,
  unit_name text not null,
  quantity numeric(18,3) not null check (quantity > 0),
  unit_price numeric(18,2) not null check (unit_price >= 0),
  discount_amount numeric(18,2) not null default 0 check (discount_amount >= 0),
  line_total numeric(18,2) not null check (line_total >= 0),
  hpp_snapshot numeric(18,6) not null default 0 check (hpp_snapshot >= 0),
  margin_snapshot numeric(18,2) not null default 0,
  token_listrik varchar(20) check (token_listrik is null or token_listrik ~ '^[0-9]{20}$'),
  metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata) = 'object'),
  created_at timestamptz not null default now(),
  unique (sale_id, line_no),
  foreign key (store_id, sale_id) references public.sales(store_id, id) on delete restrict,
  foreign key (store_id, product_id) references public.products(store_id, id) on delete restrict
);

create index sale_items_product_idx on public.sale_items(store_id, product_id, created_at desc);

create table public.sale_payments (
  id uuid primary key default gen_random_uuid(),
  sale_id uuid not null,
  store_id uuid not null references public.stores(id) on delete restrict,
  payment_method text not null check (payment_method in ('TUNAI', 'QRIS', 'GOPAY', 'BANK', 'BON')),
  account_code text not null,
  amount numeric(18,2) not null check (amount >= 0),
  reference text,
  received_at timestamptz not null default now(),
  journal_id uuid,
  created_at timestamptz not null default now(),
  foreign key (store_id, sale_id) references public.sales(store_id, id) on delete restrict
);

create table public.returns (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  return_no text not null,
  sale_id uuid not null,
  period_id uuid not null,
  reason text not null check (length(trim(reason)) > 0),
  total numeric(18,2) not null default 0 check (total >= 0),
  evidence_drive_file_id uuid,
  journal_id uuid,
  returned_at timestamptz not null default now(),
  created_by uuid references public.users(id) on delete restrict,
  unique (store_id, return_no),
  unique (store_id, id),
  foreign key (store_id, sale_id) references public.sales(store_id, id) on delete restrict,
  foreign key (store_id, period_id) references public.periods(store_id, id) on delete restrict
);

create table public.return_items (
  id uuid primary key default gen_random_uuid(),
  return_id uuid not null,
  store_id uuid not null references public.stores(id) on delete restrict,
  sale_item_id uuid not null references public.sale_items(id) on delete restrict,
  quantity numeric(18,3) not null check (quantity > 0),
  amount numeric(18,2) not null check (amount >= 0),
  hpp_snapshot numeric(18,6) not null check (hpp_snapshot >= 0),
  unique (return_id, sale_item_id),
  foreign key (store_id, return_id) references public.returns(store_id, id) on delete restrict
);

create table public.receivables (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  sale_id uuid unique,
  source_type text not null check (source_type in ('SALE', 'PEMDES')),
  invoice_no text not null,
  customer_name text not null,
  principal numeric(18,2) not null check (principal >= 0),
  paid_amount numeric(18,2) not null default 0 check (paid_amount >= 0),
  due_date date not null,
  reminder_days integer not null default 3 check (reminder_days >= 0),
  status text not null default 'OPEN' check (status in ('OPEN', 'PAID', 'VOID')),
  last_reminder_at timestamptz,
  note text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, invoice_no),
  unique (store_id, id),
  foreign key (store_id, sale_id) references public.sales(store_id, id) on delete restrict,
  check (paid_amount <= principal)
);

create index receivables_aging_idx on public.receivables(store_id, status, due_date);

create table public.installments (
  id uuid primary key default gen_random_uuid(),
  receivable_id uuid not null,
  store_id uuid not null references public.stores(id) on delete restrict,
  installment_no text not null,
  amount numeric(18,2) not null check (amount > 0),
  payment_method text not null check (payment_method in ('TUNAI', 'QRIS', 'GOPAY', 'BANK')),
  account_code text not null,
  paid_at timestamptz not null default now(),
  reference text,
  note text not null default '',
  journal_id uuid,
  created_by uuid references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  unique (store_id, installment_no),
  foreign key (store_id, receivable_id) references public.receivables(store_id, id) on delete restrict
);

create index installments_receivable_time_idx on public.installments(store_id, receivable_id, paid_at);

-- ---------------------------------------------------------------------------
-- Kas/beban manual, GoPay, aset, payroll, pajak, dan bagi hasil
-- ---------------------------------------------------------------------------
create table public.cash_transactions (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  transaction_no text not null,
  transaction_type text not null check (
    transaction_type in ('EXPENSE', 'OTHER_INCOME', 'CAPITAL_IN', 'CAPITAL_OUT', 'TRANSFER',
                         'GOPAY_TOPUP', 'GOPAY_ADMIN', 'TAX_PAYMENT', 'PADES_PAYMENT', 'PAYROLL',
                         'RECONCILIATION')
  ),
  transaction_at timestamptz not null default now(),
  from_account_code text,
  to_account_code text,
  amount numeric(18,2) not null check (amount > 0),
  category text not null default '',
  description text not null default '',
  reason text,
  reference text,
  evidence_drive_file_id uuid,
  journal_id uuid,
  created_by uuid references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  unique (store_id, transaction_no)
);

create index cash_transactions_time_idx on public.cash_transactions(store_id, transaction_at desc);

create table public.gopay_reconciliations (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  period_id uuid not null,
  statement_start date not null,
  statement_end date not null,
  system_balance numeric(18,2) not null,
  statement_balance numeric(18,2) not null,
  difference numeric(18,2) generated always as (statement_balance - system_balance) stored,
  reason text,
  journal_id uuid,
  reconciled_by uuid references public.users(id) on delete restrict,
  reconciled_at timestamptz not null default now(),
  unique (store_id, period_id),
  foreign key (store_id, period_id) references public.periods(store_id, id) on delete restrict,
  check (statement_end >= statement_start)
);

create table public.assets (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  asset_code text not null,
  name text not null,
  category text not null,
  is_land boolean not null default false,
  acquisition_date date not null,
  in_service_date date not null,
  acquisition_cost numeric(18,2) not null check (acquisition_cost >= 0),
  salvage_value numeric(18,2) not null default 0 check (salvage_value >= 0),
  useful_life_months integer check (useful_life_months is null or useful_life_months > 0),
  asset_account_code text not null check (asset_account_code in ('1-210', '1-220')),
  accumulated_account_code text not null default '1-290',
  expense_account_code text not null default '5-309',
  status text not null default 'ACTIVE' check (status in ('ACTIVE', 'DISPOSED')),
  disposed_at date,
  disposal_proceeds numeric(18,2) not null default 0 check (disposal_proceeds >= 0),
  disposal_journal_id uuid,
  acquisition_journal_id uuid,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, asset_code),
  unique (store_id, id),
  check (is_land = false or useful_life_months is null)
);

create table public.depreciation_entries (
  id uuid primary key default gen_random_uuid(),
  asset_id uuid not null,
  store_id uuid not null references public.stores(id) on delete restrict,
  period_id uuid not null,
  amount numeric(18,2) not null check (amount >= 0),
  accumulated_amount numeric(18,2) not null check (accumulated_amount >= 0),
  journal_id uuid,
  created_at timestamptz not null default now(),
  unique (asset_id, period_id),
  foreign key (store_id, asset_id) references public.assets(store_id, id) on delete restrict,
  foreign key (store_id, period_id) references public.periods(store_id, id) on delete restrict
);

create table public.employees (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  employee_code text not null,
  name text not null,
  position text not null default '',
  base_salary numeric(18,2) not null default 500000 check (base_salary >= 0),
  allowance numeric(18,2) not null default 0 check (allowance >= 0),
  deduction numeric(18,2) not null default 0 check (deduction >= 0),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, employee_code)
);

create table public.payrolls (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  employee_id uuid not null references public.employees(id) on delete restrict,
  period_id uuid not null,
  base_salary numeric(18,2) not null check (base_salary >= 0),
  allowance numeric(18,2) not null default 0 check (allowance >= 0),
  deduction numeric(18,2) not null default 0 check (deduction >= 0),
  net_salary numeric(18,2) generated always as (base_salary + allowance - deduction) stored,
  status text not null default 'DRAFT' check (status in ('DRAFT', 'PAID', 'VOID')),
  paid_at timestamptz,
  payment_account_code text check (payment_account_code in ('1-100', '1-105')),
  journal_id uuid,
  created_by uuid references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  unique (employee_id, period_id),
  foreign key (store_id, period_id) references public.periods(store_id, id) on delete restrict,
  check (base_salary + allowance >= deduction)
);

create table public.tax_months (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  period_id uuid not null,
  omzet numeric(18,2) not null default 0 check (omzet >= 0),
  tax_rate numeric(9,6) not null default 0.005000 check (tax_rate >= 0),
  tax_amount numeric(18,2) not null default 0 check (tax_amount >= 0),
  status text not null default 'ACCRUED' check (status in ('ACCRUED', 'PAID')),
  accrual_journal_id uuid,
  payment_journal_id uuid,
  paid_at timestamptz,
  reported_at date,
  bpe_ntpn text,
  evidence_drive_file_id uuid,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, period_id),
  foreign key (store_id, period_id) references public.periods(store_id, id) on delete restrict
);

create table public.pades_months (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  period_id uuid not null,
  omzet numeric(18,2) not null default 0 check (omzet >= 0),
  tier_rate numeric(9,6) not null default 0 check (tier_rate >= 0),
  amount numeric(18,2) not null default 0 check (amount >= 0),
  status text not null default 'ACCRUED' check (status in ('ACCRUED', 'PAID')),
  accrual_journal_id uuid,
  payment_journal_id uuid,
  approved_by uuid references public.users(id) on delete restrict,
  approved_at timestamptz,
  paid_at timestamptz,
  note text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, period_id),
  foreign key (store_id, period_id) references public.periods(store_id, id) on delete restrict
);

-- ---------------------------------------------------------------------------
-- Drive, rotasi, kompaksi, tutup buku, notifikasi, template, dan audit
-- ---------------------------------------------------------------------------
create table public.drive_files (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  drive_file_id text not null,
  fiscal_year integer not null check (fiscal_year between 2000 and 2200),
  category text not null check (category in ('LAPORAN', 'INVOICE', 'LOGO', 'ASET', 'ARSIP', 'BUKTI', 'LAINNYA')),
  file_name text not null,
  mime_type text not null default 'application/octet-stream',
  size_bytes bigint not null default 0 check (size_bytes >= 0),
  checksum text,
  is_permanent boolean not null default false,
  verified_at timestamptz,
  uploaded_at timestamptz not null default now(),
  permanently_deleted_at timestamptz,
  metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata) = 'object'),
  unique (store_id, drive_file_id),
  unique (store_id, id)
);

create index drive_files_rotation_idx
  on public.drive_files(store_id, fiscal_year, is_permanent, permanently_deleted_at);

alter table public.profiles
  add constraint profiles_logo_drive_file_fk
  foreign key (store_id, logo_drive_file_id) references public.drive_files(store_id, id) on delete restrict;
alter table public.year_summaries
  add constraint year_summaries_archive_drive_file_fk
  foreign key (store_id, archive_drive_file_id) references public.drive_files(store_id, id) on delete restrict;
alter table public.purchases
  add constraint purchases_note_drive_file_fk
  foreign key (store_id, note_drive_file_id) references public.drive_files(store_id, id) on delete restrict;
alter table public.opnames
  add constraint opnames_news_drive_file_fk
  foreign key (store_id, news_drive_file_id) references public.drive_files(store_id, id) on delete restrict;
alter table public.returns
  add constraint returns_evidence_drive_file_fk
  foreign key (store_id, evidence_drive_file_id) references public.drive_files(store_id, id) on delete restrict;
alter table public.cash_transactions
  add constraint cash_transactions_evidence_drive_file_fk
  foreign key (store_id, evidence_drive_file_id) references public.drive_files(store_id, id) on delete restrict;
alter table public.tax_months
  add constraint tax_months_evidence_drive_file_fk
  foreign key (store_id, evidence_drive_file_id) references public.drive_files(store_id, id) on delete restrict;

create table public.rotation_runs (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  fiscal_year integer not null check (fiscal_year between 2000 and 2200),
  trigger_type text not null check (trigger_type in ('FIRST_OPEN', 'MANUAL')),
  status text not null default 'RUNNING' check (status in ('RUNNING', 'VERIFIED', 'COMPLETED', 'FAILED')),
  verification_status text not null default 'PENDING' check (verification_status in ('PENDING', 'VERIFIED', 'FAILED')),
  files_deleted integer not null default 0 check (files_deleted >= 0),
  bytes_freed bigint not null default 0 check (bytes_freed >= 0),
  details jsonb not null default '{}'::jsonb check (jsonb_typeof(details) = 'object'),
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  unique (store_id, fiscal_year, trigger_type)
);

create table public.closing_runs (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  period_id uuid not null,
  closing_type text not null check (closing_type in ('MONTH', 'YEAR')),
  status text not null default 'RUNNING' check (status in ('RUNNING', 'COMPLETED', 'FAILED')),
  news_drive_file_id uuid,
  lpj_drive_file_id uuid,
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  error_message text,
  unique (store_id, period_id, closing_type),
  foreign key (store_id, period_id) references public.periods(store_id, id) on delete restrict,
  foreign key (store_id, news_drive_file_id) references public.drive_files(store_id, id) on delete restrict,
  foreign key (store_id, lpj_drive_file_id) references public.drive_files(store_id, id) on delete restrict
);

create table public.notifications (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  category text not null,
  title text not null,
  body text not null,
  payload jsonb not null default '{}'::jsonb check (jsonb_typeof(payload) = 'object'),
  is_read boolean not null default false,
  read_at timestamptz,
  created_at timestamptz not null default now(),
  check ((is_read = false and read_at is null) or (is_read = true and read_at is not null))
);

create index notifications_store_unread_idx on public.notifications(store_id, is_read, created_at desc);

create table public.text_templates (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  template_key text not null,
  content text not null,
  version integer not null default 1 check (version > 0),
  updated_by uuid references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (store_id, template_key)
);

create table public.audit_log (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  occurred_at timestamptz not null default now(),
  actor_id uuid references public.users(id) on delete restrict,
  device_id uuid references public.devices(id) on delete restrict,
  action text not null,
  entity_type text not null,
  entity_id uuid,
  reason text,
  before_data jsonb,
  after_data jsonb,
  previous_hash text,
  entry_hash text not null,
  metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata) = 'object')
);

create index audit_log_store_time_idx on public.audit_log(store_id, occurred_at, id);
create index audit_log_entity_idx on public.audit_log(store_id, entity_type, entity_id);

-- ---------------------------------------------------------------------------
-- Trigger updated_at dan perlindungan integritas append-only
-- ---------------------------------------------------------------------------
do $$
declare
  table_name text;
begin
  foreach table_name in array array[
    'stores', 'users', 'profiles', 'devices', 'drafts', 'coa_accounts', 'periods',
    'journals', 'products', 'sales', 'receivables', 'assets', 'employees',
    'tax_months', 'pades_months', 'text_templates'
  ]
  loop
    execute format(
      'create trigger %I before update on public.%I for each row execute function app.set_updated_at()',
      table_name || '_set_updated_at', table_name
    );
  end loop;
end;
$$;

create or replace function app.prevent_mutation()
returns trigger
language plpgsql
as $$
begin
  raise exception 'Tabel % bersifat append-only', tg_table_name using errcode = '55000';
end;
$$;

create trigger stock_moves_append_only
before update or delete on public.stock_moves
for each row execute function app.prevent_mutation();
create trigger journal_lines_append_only_delete
before delete on public.journal_lines
for each row execute function app.prevent_mutation();
create trigger audit_log_append_only
before update or delete on public.audit_log
for each row execute function app.prevent_mutation();
create trigger installments_append_only
before update or delete on public.installments
for each row execute function app.prevent_mutation();

create or replace function app.prevent_posted_sale_item_mutation()
returns trigger
language plpgsql
as $$
begin
  raise exception 'Snapshot HPP dan item penjualan resmi immutable' using errcode = '55000';
end;
$$;

create trigger sale_items_immutable
before update or delete on public.sale_items
for each row execute function app.prevent_posted_sale_item_mutation();

-- Jurnal yang sudah posted wajib balance pada akhir transaksi database.
create or replace function app.enforce_journal_balance()
returns trigger
language plpgsql
as $$
declare
  target_journal_id uuid;
  journal_status timestamptz;
  total_debit numeric(18,2);
  total_credit numeric(18,2);
begin
  if tg_table_name = 'journals' then
    target_journal_id := new.id;
  else
    target_journal_id := new.journal_id;
  end if;

  select posted_at into journal_status from public.journals where id = target_journal_id;
  if journal_status is null then
    return null;
  end if;

  select coalesce(sum(debit), 0), coalesce(sum(credit), 0)
    into total_debit, total_credit
  from public.journal_lines
  where journal_id = target_journal_id;

  if total_debit <> total_credit or total_debit <= 0 then
    raise exception 'Jurnal % tidak balance: debit %, kredit %', target_journal_id, total_debit, total_credit
      using errcode = '23514';
  end if;
  return null;
end;
$$;

create constraint trigger journals_balance_check
after insert or update of posted_at on public.journals
deferrable initially deferred
for each row execute function app.enforce_journal_balance();

create constraint trigger journal_lines_balance_check
after insert or update of debit, credit on public.journal_lines
deferrable initially deferred
for each row execute function app.enforce_journal_balance();
