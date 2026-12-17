-- P4: onboarding, COA default, dan saldo awal subledger.

alter table public.journals add column if not exists journal_date date default current_date;

create or replace function app.seed_default_coa(p_store_id uuid)
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  insert into public.coa_accounts(
    store_id, code, name, account_type, normal_balance, is_system
  )
  select p_store_id, account.code, account.name, account.account_type, account.normal_balance, true
  from (
    values
      ('1-100', 'Kas Tunai', 'ASSET', 'DEBIT'),
      ('1-101', 'Saldo GoPay tunggal', 'ASSET', 'DEBIT'),
      ('1-105', 'Bank', 'ASSET', 'DEBIT'),
      ('1-110', 'Piutang', 'ASSET', 'DEBIT'),
      ('1-130', 'Dibayar di Muka', 'ASSET', 'DEBIT'),
      ('1-200', 'Persediaan', 'ASSET', 'DEBIT'),
      ('1-210', 'Tanah/Bangunan', 'ASSET', 'DEBIT'),
      ('1-220', 'Aset Tetap Lain', 'ASSET', 'DEBIT'),
      ('1-290', 'Akumulasi Penyusutan', 'ASSET', 'CREDIT'),
      ('2-101', 'Hutang Lancar', 'LIABILITY', 'CREDIT'),
      ('2-201', 'Utang PADes', 'LIABILITY', 'CREDIT'),
      ('2-202', 'Utang Pajak', 'LIABILITY', 'CREDIT'),
      ('2-301', 'Hutang Jangka Panjang', 'LIABILITY', 'CREDIT'),
      ('3-101', 'Modal Disetor', 'EQUITY', 'CREDIT'),
      ('3-200', 'Penarikan Modal/Distribusi Laba', 'EQUITY', 'DEBIT'),
      ('3-300', 'Laba Ditahan', 'EQUITY', 'CREDIT'),
      ('3-900', 'Ikhtisar Laba Sementara', 'EQUITY', 'CREDIT'),
      ('4-101', 'Pendapatan Unit ATK', 'REVENUE', 'CREDIT'),
      ('4-102', 'Pendapatan Unit Fotocopy/Print', 'REVENUE', 'CREDIT'),
      ('4-103', 'Pendapatan Unit Banner', 'REVENUE', 'CREDIT'),
      ('4-201', 'Pendapatan Jasa PLN', 'REVENUE', 'CREDIT'),
      ('4-202', 'Margin Token Listrik', 'REVENUE', 'CREDIT'),
      ('4-203', 'Margin Pulsa', 'REVENUE', 'CREDIT'),
      ('4-204', 'Margin Paket Data', 'REVENUE', 'CREDIT'),
      ('4-205', 'Margin E-Wallet', 'REVENUE', 'CREDIT'),
      ('4-900', 'Pendapatan Lain-lain', 'REVENUE', 'CREDIT'),
      ('5-100', 'HPP', 'EXPENSE', 'DEBIT'),
      ('5-200', 'Kerugian Persediaan', 'EXPENSE', 'DEBIT'),
      ('5-301', 'Beban Gaji', 'EXPENSE', 'DEBIT'),
      ('5-302', 'Beban ATK', 'EXPENSE', 'DEBIT'),
      ('5-303', 'Beban Konsumsi', 'EXPENSE', 'DEBIT'),
      ('5-304', 'Beban Transport', 'EXPENSE', 'DEBIT'),
      ('5-305', 'Beban Listrik/Air Sendiri', 'EXPENSE', 'DEBIT'),
      ('5-306', 'Beban Internet', 'EXPENSE', 'DEBIT'),
      ('5-307', 'Beban Sewa', 'EXPENSE', 'DEBIT'),
      ('5-308', 'Beban Perawatan', 'EXPENSE', 'DEBIT'),
      ('5-309', 'Beban Penyusutan', 'EXPENSE', 'DEBIT'),
      ('5-310', 'Beban Perlengkapan', 'EXPENSE', 'DEBIT'),
      ('5-311', 'Admin Bank/Top-up', 'EXPENSE', 'DEBIT'),
      ('5-601', 'Beban Pajak', 'EXPENSE', 'DEBIT'),
      ('5-701', 'Beban Bagi Hasil', 'EXPENSE', 'DEBIT'),
      ('5-900', 'Beban Lain-lain', 'EXPENSE', 'DEBIT')
  ) as account(code, name, account_type, normal_balance)
  on conflict (store_id, code) do nothing;
end;
$$;

create or replace function app.seed_default_coa_trigger()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  perform app.seed_default_coa(new.id);
  return new;
end;
$$;

create trigger stores_seed_default_coa
after insert on public.stores
for each row execute function app.seed_default_coa_trigger();

-- Lengkapi toko yang sudah ada sebelum trigger dipasang.
do $$
declare
  store_row record;
begin
  for store_row in select id from public.stores loop
    perform app.seed_default_coa(store_row.id);
  end loop;
end;
$$;

create or replace function app.ensure_month_period(p_store_id uuid, p_date date)
returns uuid
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_period_id uuid;
  v_year integer := extract(year from p_date)::integer;
  v_month integer := extract(month from p_date)::integer;
begin
  select id into v_period_id
  from public.periods
  where store_id = p_store_id and period_type = 'MONTH' and year = v_year and month = v_month;
  if v_period_id is not null then
    return v_period_id;
  end if;

  insert into public.periods(
    store_id, period_type, year, month, starts_on, ends_on, status
  ) values (
    p_store_id,
    'MONTH',
    v_year,
    v_month,
    date_trunc('month', p_date)::date,
    (date_trunc('month', p_date) + interval '1 month - 1 day')::date,
    'OPEN'
  )
  returning id into v_period_id;
  return v_period_id;
end;
$$;

create table public.opening_balance_batches (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  batch_no text not null,
  status text not null default 'DRAFT' check (status in ('DRAFT', 'POSTED', 'VOID')),
  total_debit numeric(18,2) not null default 0 check (total_debit >= 0),
  total_credit numeric(18,2) not null default 0 check (total_credit >= 0),
  modal_credit numeric(18,2) not null default 0 check (modal_credit >= 0),
  journal_id uuid,
  created_by uuid references public.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  posted_at timestamptz,
  unique (store_id, batch_no),
  unique (store_id, id)
);

create table public.opening_balance_items (
  id uuid primary key default gen_random_uuid(),
  batch_id uuid not null,
  store_id uuid not null references public.stores(id) on delete restrict,
  account_id uuid not null,
  line_no integer not null check (line_no > 0),
  subledger_type text not null default 'NONE' check (
    subledger_type in ('NONE', 'CASH', 'GOPAY', 'BANK', 'RECEIVABLE', 'INVENTORY', 'FIXED_ASSET')
  ),
  subledger_reference text,
  import_key text,
  description text not null default '',
  debit numeric(18,2) not null default 0 check (debit >= 0),
  credit numeric(18,2) not null default 0 check (credit >= 0),
  metadata jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata) = 'object'),
  created_at timestamptz not null default now(),
  check ((debit > 0 and credit = 0) or (credit > 0 and debit = 0)),
  unique (batch_id, line_no),
  foreign key (store_id, batch_id) references public.opening_balance_batches(store_id, id) on delete restrict,
  foreign key (store_id, account_id) references public.coa_accounts(store_id, id) on delete restrict
);

create unique index opening_balance_import_key_unique_idx
  on public.opening_balance_items(store_id, import_key)
  where import_key is not null;

alter table public.opening_balance_batches enable row level security;
alter table public.opening_balance_items enable row level security;

create policy opening_batches_tenant_select on public.opening_balance_batches
for select to authenticated using (app.can_access_store(store_id));
create policy opening_batches_tenant_insert on public.opening_balance_batches
for insert to authenticated with check (app.can_access_store(store_id));
create policy opening_batches_tenant_update on public.opening_balance_batches
for update to authenticated using (app.can_access_store(store_id))
with check (app.can_access_store(store_id));
create policy opening_items_tenant_select on public.opening_balance_items
for select to authenticated using (app.can_access_store(store_id));
create policy opening_items_tenant_insert on public.opening_balance_items
for insert to authenticated with check (app.can_access_store(store_id));

create or replace function app.prevent_posted_opening_mutation()
returns trigger
language plpgsql
as $$
begin
  if old.status = 'POSTED' then
    raise exception 'Saldo awal yang sudah diposting immutable' using errcode = '55000';
  end if;
  if tg_op = 'DELETE' then
    return old;
  end if;
  return new;
end;
$$;

create trigger opening_batches_immutable
before update or delete on public.opening_balance_batches
for each row execute function app.prevent_posted_opening_mutation();

create or replace function app.prevent_posted_opening_item_mutation()
returns trigger
language plpgsql
as $$
begin
  if exists (
    select 1 from public.opening_balance_batches b
    where b.id = old.batch_id and b.status = 'POSTED'
  ) then
    raise exception 'Rincian saldo awal yang sudah diposting immutable' using errcode = '55000';
  end if;
  if tg_op = 'DELETE' then
    return old;
  end if;
  return new;
end;
$$;

create trigger opening_items_immutable
before update or delete on public.opening_balance_items
for each row execute function app.prevent_posted_opening_item_mutation();

create or replace function public.create_opening_balance_batch(
  p_items jsonb,
  p_batch_no text default null
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_batch_id uuid;
  v_batch_no text;
  v_item jsonb;
  v_line_no integer := 0;
  v_account_id uuid;
  v_account_type text;
  v_debit numeric(18,2);
  v_credit numeric(18,2);
  v_total_debit numeric(18,2) := 0;
  v_total_credit numeric(18,2) := 0;
  v_import_key text;
begin
  if not app.can_access_store(v_store_id) then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception 'OPENING_ITEMS_REQUIRED' using errcode = '22023';
  end if;

  v_batch_no := coalesce(
    nullif(trim(p_batch_no), ''),
    'OPEN-' || to_char(now() at time zone 'Asia/Jakarta', 'YYYYMMDD-HH24MISS') || '-' ||
      upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 6))
  );

  insert into public.opening_balance_batches(store_id, batch_no, created_by)
  values (v_store_id, v_batch_no, app.current_user_id())
  returning id into v_batch_id;

  for v_item in select value from jsonb_array_elements(p_items) loop
    v_line_no := v_line_no + 1;
    v_account_id := null;
    if nullif(v_item ->> 'account_id', '') is not null then
      v_account_id := (v_item ->> 'account_id')::uuid;
    elsif nullif(v_item ->> 'account_code', '') is not null then
      select id into v_account_id
      from public.coa_accounts
      where store_id = v_store_id and code = v_item ->> 'account_code' and deleted_at is null;
    end if;
    if v_account_id is null then
      raise exception 'ACCOUNT_NOT_FOUND line %', v_line_no using errcode = '22023';
    end if;

    select account_type into v_account_type
    from public.coa_accounts
    where id = v_account_id and store_id = v_store_id;
    if v_account_type is distinct from 'ASSET' then
      raise exception 'OPENING_ONLY_ASSET line %', v_line_no using errcode = '22023';
    end if;

    v_debit := coalesce((v_item ->> 'debit')::numeric, 0);
    v_credit := coalesce((v_item ->> 'credit')::numeric, 0);
    if not ((v_debit > 0 and v_credit = 0) or (v_credit > 0 and v_debit = 0)) then
      raise exception 'INVALID_OPENING_AMOUNT line %', v_line_no using errcode = '22023';
    end if;
    v_import_key := nullif(trim(v_item ->> 'import_key'), '');
    if v_import_key is not null and exists (
      select 1 from public.opening_balance_items
      where store_id = v_store_id and import_key = v_import_key
    ) then
      raise exception 'DUPLICATE_IMPORT_KEY %', v_import_key using errcode = '23505';
    end if;

    insert into public.opening_balance_items(
      batch_id, store_id, account_id, line_no, subledger_type, subledger_reference,
      import_key, description, debit, credit, metadata
    ) values (
      v_batch_id,
      v_store_id,
      v_account_id,
      v_line_no,
      coalesce(nullif(v_item ->> 'subledger_type', ''), 'NONE'),
      v_item ->> 'subledger_reference',
      v_import_key,
      coalesce(v_item ->> 'description', ''),
      v_debit,
      v_credit,
      coalesce(v_item -> 'metadata', '{}'::jsonb)
    );
    v_total_debit := v_total_debit + v_debit;
    v_total_credit := v_total_credit + v_credit;
  end loop;

  update public.opening_balance_batches
  set total_debit = v_total_debit, total_credit = v_total_credit
  where id = v_batch_id;

  return json_build_object(
    'status', 'DRAFT',
    'batch_id', v_batch_id,
    'batch_no', v_batch_no,
    'total_debit', v_total_debit,
    'total_credit', v_total_credit
  );
end;
$$;

create or replace function public.post_opening_balance_batch(
  p_batch_id uuid,
  p_opening_date date default current_date
)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_batch public.opening_balance_batches%rowtype;
  v_period_id uuid;
  v_journal_id uuid;
  v_modal_account_id uuid;
  v_item public.opening_balance_items%rowtype;
  v_line_no integer := 0;
  v_modal_credit numeric(18,2);
  v_product_id uuid;
  v_quantity numeric(18,3);
  v_unit_cost numeric(18,6);
  v_principal numeric(18,2);
begin
  if not app.can_access_store(v_store_id) then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;

  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text, 1));
  select * into v_batch
  from public.opening_balance_batches
  where id = p_batch_id and store_id = v_store_id
  for update;
  if not found then
    return json_build_object('status', 'NOT_FOUND');
  end if;
  if v_batch.status = 'POSTED' then
    return json_build_object('status', 'ALREADY_POSTED', 'journal_id', v_batch.journal_id);
  end if;
  if v_batch.status <> 'DRAFT' then
    return json_build_object('status', 'INVALID_STATUS');
  end if;
  if v_batch.total_debit <= 0 or v_batch.total_debit < v_batch.total_credit then
    raise exception 'OPENING_NOT_BALANCED' using errcode = '23514';
  end if;

  v_modal_credit := v_batch.total_debit - v_batch.total_credit;
  select id into v_modal_account_id
  from public.coa_accounts where store_id = v_store_id and code = '3-101';
  if v_modal_account_id is null then
    raise exception 'MODAL_ACCOUNT_MISSING' using errcode = '22023';
  end if;
  v_period_id := app.ensure_month_period(v_store_id, p_opening_date);

  insert into public.journals(
    store_id, period_id, journal_no, journal_date, source_type, source_id, description,
    reason, posted_at, created_by
  ) values (
    v_store_id,
    v_period_id,
    'JV-' || v_batch.batch_no,
    p_opening_date,
    'OPENING_BALANCE',
    v_batch.id,
    'Saldo awal dan setoran modal',
    'Wizard saldo awal',
    now(),
    app.current_user_id()
  )
  returning id into v_journal_id;

  for v_item in
    select * from public.opening_balance_items
    where batch_id = v_batch.id
    order by line_no
  loop
    v_line_no := v_line_no + 1;
    insert into public.journal_lines(
      journal_id, store_id, account_id, line_no, description, debit, credit
    ) values (
      v_journal_id, v_store_id, v_item.account_id, v_line_no,
      v_item.description, v_item.debit, v_item.credit
    );

    if v_item.subledger_type = 'INVENTORY' then
      v_product_id := (v_item.metadata ->> 'product_id')::uuid;
      v_quantity := coalesce((v_item.metadata ->> 'quantity')::numeric, 0);
      v_unit_cost := coalesce((v_item.metadata ->> 'unit_cost')::numeric, 0);
      if v_quantity <= 0 then
        raise exception 'OPENING_STOCK_QTY_REQUIRED' using errcode = '22023';
      end if;
      if not exists (
        select 1 from public.products where id = v_product_id and store_id = v_store_id
      ) then
        raise exception 'OPENING_PRODUCT_NOT_FOUND' using errcode = '22023';
      end if;
      insert into public.stock_moves(
        store_id, product_id, move_type, quantity_delta, unit_cost, value_delta,
        reference_type, reference_id, note, created_by
      ) values (
        v_store_id, v_product_id, 'OPENING', v_quantity, v_unit_cost,
        round(v_quantity * v_unit_cost, 2), 'OPENING_BALANCE', v_batch.id,
        'Saldo awal persediaan', app.current_user_id()
      );
      update public.products
      set moving_average_cost = v_unit_cost
      where id = v_product_id and store_id = v_store_id;
    elsif v_item.subledger_type = 'RECEIVABLE' then
      v_principal := v_item.debit - v_item.credit;
      if v_principal <= 0 or nullif(v_item.metadata ->> 'invoice_no', '') is null then
        raise exception 'OPENING_RECEIVABLE_DATA_REQUIRED' using errcode = '22023';
      end if;
      insert into public.receivables(
        store_id, sale_id, source_type, invoice_no, customer_name,
        principal, paid_amount, due_date, reminder_days, note
      ) values (
        v_store_id,
        null,
        'PEMDES',
        v_item.metadata ->> 'invoice_no',
        coalesce(nullif(v_item.metadata ->> 'customer_name', ''), v_item.description),
        v_principal,
        0,
        coalesce((v_item.metadata ->> 'due_date')::date, p_opening_date),
        coalesce((v_item.metadata ->> 'reminder_days')::integer, 3),
        v_item.description
      );
    elsif v_item.subledger_type = 'FIXED_ASSET' and v_item.debit > 0 then
      if nullif(v_item.metadata ->> 'asset_code', '') is null then
        raise exception 'OPENING_ASSET_DATA_REQUIRED' using errcode = '22023';
      end if;
      insert into public.assets(
        store_id, asset_code, name, category, is_land, acquisition_date,
        in_service_date, acquisition_cost, salvage_value, useful_life_months,
        asset_account_code, acquisition_journal_id
      ) values (
        v_store_id,
        v_item.metadata ->> 'asset_code',
        coalesce(nullif(v_item.metadata ->> 'asset_name', ''), v_item.description),
        coalesce(nullif(v_item.metadata ->> 'category', ''), 'Aset Tetap'),
        coalesce((v_item.metadata ->> 'is_land')::boolean, false),
        coalesce((v_item.metadata ->> 'acquisition_date')::date, p_opening_date),
        coalesce((v_item.metadata ->> 'in_service_date')::date, p_opening_date),
        v_item.debit,
        0,
        (v_item.metadata ->> 'useful_life_months')::integer,
        (select code from public.coa_accounts where id = v_item.account_id),
        v_journal_id
      );
    end if;
  end loop;

  if v_modal_credit > 0 then
    v_line_no := v_line_no + 1;
    insert into public.journal_lines(
      journal_id, store_id, account_id, line_no, description, debit, credit
    ) values (
      v_journal_id, v_store_id, v_modal_account_id, v_line_no,
      'Setoran Saldo Awal', 0, v_modal_credit
    );
  end if;

  update public.opening_balance_batches
  set status = 'POSTED',
      modal_credit = v_modal_credit,
      journal_id = v_journal_id,
      posted_at = now()
  where id = v_batch.id;

  return json_build_object(
    'status', 'POSTED',
    'batch_id', v_batch.id,
    'journal_id', v_journal_id,
    'total_debit', v_batch.total_debit,
    'total_credit', v_batch.total_credit,
    'modal_credit', v_modal_credit
  );
end;
$$;

create or replace function public.get_onboarding_status()
returns json
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_coa_count integer;
  v_opening_posted boolean;
  v_profile_complete boolean;
  v_training_mode boolean;
begin
  if not app.can_access_store(v_store_id) then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  select count(*) into v_coa_count from public.coa_accounts where store_id = v_store_id and deleted_at is null;
  select exists (
    select 1 from public.opening_balance_batches
    where store_id = v_store_id and status = 'POSTED'
  ) into v_opening_posted;
  select (
    nullif(trim(p.entity_name), '') is not null
    and nullif(trim(p.address), '') is not null
    and nullif(trim(p.phone), '') is not null
  ) into v_profile_complete
  from public.profiles p where p.store_id = v_store_id;
  select s.training_mode into v_training_mode from public.stores s where s.id = v_store_id;

  return json_build_object(
    'coa_count', v_coa_count,
    'coa_ready', v_coa_count >= 40,
    'opening_balance_posted', coalesce(v_opening_posted, false),
    'profile_complete', coalesce(v_profile_complete, false),
    'training_mode', coalesce(v_training_mode, false),
    'ready', v_coa_count >= 40 and coalesce(v_opening_posted, false)
  );
end;
$$;

create or replace function public.set_training_mode(p_enabled boolean)
returns json
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
begin
  if not app.can_access_store(v_store_id) then
    raise exception 'AUTH_DEVICE_REQUIRED' using errcode = '42501';
  end if;
  update public.stores set training_mode = p_enabled where id = v_store_id;
  return json_build_object('status', 'OK', 'training_mode', p_enabled);
end;
$$;

revoke all on function public.create_opening_balance_batch(jsonb, text) from public;
revoke all on function public.post_opening_balance_batch(uuid, date) from public;
revoke all on function public.get_onboarding_status() from public;
revoke all on function public.set_training_mode(boolean) from public;
revoke all on function app.seed_default_coa(uuid) from public;
revoke all on function app.ensure_month_period(uuid, date) from public;

grant execute on function public.create_opening_balance_batch(jsonb, text) to authenticated;
grant execute on function public.post_opening_balance_batch(uuid, date) to authenticated;
grant execute on function public.get_onboarding_status() to authenticated;
grant execute on function public.set_training_mode(boolean) to authenticated;

grant select, insert, update on public.opening_balance_batches to authenticated;
grant select, insert on public.opening_balance_items to authenticated;
