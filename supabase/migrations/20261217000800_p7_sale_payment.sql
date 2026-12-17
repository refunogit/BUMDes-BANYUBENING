-- P7: pembayaran lunas/sebagian/hutang, diskon teraudit, HPP, stok, dan jurnal penjualan.

create table if not exists public.approval_credentials (
  store_id uuid primary key references public.stores(id) on delete restrict,
  salt text not null,
  password_hash text not null,
  updated_at timestamptz not null default now()
);
alter table public.approval_credentials enable row level security;
revoke all on public.approval_credentials from public, anon, authenticated;

create or replace function app.approval_hash(p_password text, p_salt text)
returns text
language sql
immutable
set search_path = public, pg_temp
as $$
  select encode(sha256(convert_to(p_salt || ':' || p_password, 'UTF8')), 'hex');
$$;
revoke all on function app.approval_hash(text, text) from public, anon, authenticated;

create or replace function app.verify_approval_password(p_store_id uuid, p_password text)
returns boolean
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_salt text;
  v_hash text;
begin
  select salt, password_hash into v_salt, v_hash
  from public.approval_credentials
  where store_id = p_store_id;
  if v_salt is null then
    return false;
  end if;
  return app.approval_hash(coalesce(p_password, ''), v_salt) = v_hash;
end;
$$;
revoke all on function app.verify_approval_password(uuid, text) from public, anon, authenticated;

create or replace function app.require_approval(p_store_id uuid, p_password text, p_action text)
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if not app.verify_approval_password(p_store_id, p_password) then
    raise exception 'Password approval untuk % tidak valid.', p_action
      using errcode = '42501';
  end if;
end;
$$;
revoke all on function app.require_approval(uuid, text, text) from public, anon, authenticated;

create or replace function public.set_approval_password(
  p_password text,
  p_current_password text default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_salt text;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if length(coalesce(p_password, '')) < 10
     or p_password !~ '[A-Z]'
     or p_password !~ '[0-9]' then
    raise exception 'Password approval minimal 10 karakter, memuat huruf besar dan angka.'
      using errcode = '22023';
  end if;
  if exists (select 1 from public.approval_credentials where store_id = v_store_id)
     and not app.verify_approval_password(v_store_id, p_current_password) then
    raise exception 'Password approval lama tidak valid.' using errcode = '42501';
  end if;

  v_salt := encode(sha256(convert_to(gen_random_uuid()::text || clock_timestamp()::text, 'UTF8')), 'hex');
  insert into public.approval_credentials(store_id, salt, password_hash)
  values (v_store_id, v_salt, app.approval_hash(p_password, v_salt))
  on conflict (store_id) do update
    set salt = excluded.salt,
        password_hash = excluded.password_hash,
        updated_at = now();
  return jsonb_build_object('status', 'OK');
end;
$$;
grant execute on function public.set_approval_password(text, text) to authenticated;

create or replace function app.write_audit(
  p_store_id uuid,
  p_actor_id uuid,
  p_device_id uuid,
  p_action text,
  p_entity_type text,
  p_entity_id uuid,
  p_reason text,
  p_before jsonb,
  p_after jsonb,
  p_metadata jsonb default '{}'::jsonb
)
returns uuid
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_previous text;
  v_id uuid;
  v_hash text;
  v_now timestamptz := now();
begin
  perform pg_advisory_xact_lock(hashtextextended(p_store_id::text || ':audit', 0));
  select entry_hash into v_previous
  from public.audit_log
  where store_id = p_store_id
  order by occurred_at desc, id desc
  limit 1;
  v_previous := coalesce(v_previous, repeat('0', 64));
  v_hash := encode(sha256(convert_to(
    v_previous || '|' || coalesce(p_actor_id::text, '') || '|' || p_action || '|' ||
    coalesce(p_entity_id::text, '') || '|' || coalesce(p_after::text, '') || '|' ||
    v_now::text,
    'UTF8'
  )), 'hex');
  insert into public.audit_log(
    store_id, occurred_at, actor_id, device_id, action, entity_type, entity_id,
    reason, before_data, after_data, previous_hash, entry_hash, metadata
  ) values (
    p_store_id, v_now, p_actor_id, p_device_id, p_action, p_entity_type, p_entity_id,
    p_reason, p_before, p_after, v_previous, v_hash, coalesce(p_metadata, '{}'::jsonb)
  )
  returning id into v_id;
  return v_id;
end;
$$;
revoke all on function app.write_audit(uuid, uuid, uuid, text, text, uuid, text, jsonb, jsonb, jsonb)
  from public, anon, authenticated;

create or replace function app.product_revenue_code(p_product_kind text, p_special_config jsonb)
returns text
language sql
stable
set search_path = public, pg_temp
as $$
  select coalesce(
    nullif(p_special_config ->> 'revenue_account_code', ''),
    case p_product_kind
      when 'PLN_PRABAYAR' then '4-202'
      when 'PLN_PASCABAYAR' then '4-201'
      when 'PULSA' then '4-203'
      when 'PAKET_DATA' then '4-204'
      when 'EWALLET' then '4-205'
      when 'BANNER' then '4-103'
      when 'SERVICE' then '4-102'
      else '4-101'
    end
  );
$$;

create or replace function app.current_stock(p_store_id uuid, p_product_id uuid)
returns numeric(18,3)
language sql
stable
set search_path = public, pg_temp
as $$
  select coalesce(sum(quantity_delta), 0)::numeric(18,3)
  from public.stock_moves
  where store_id = p_store_id and product_id = p_product_id;
$$;

alter table public.sales add column if not exists tendered_amount numeric(18,2) not null default 0
  check (tendered_amount >= 0);
alter table public.sales add column if not exists due_date date;
alter table public.sale_payments add column if not exists tendered_amount numeric(18,2) not null default 0
  check (tendered_amount >= 0);

create or replace function public.complete_sale(p_sale jsonb)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_actor_id uuid := app.current_user_id();
  v_device_id uuid := app.current_device_id();
  v_sale_id uuid;
  v_existing record;
  v_sale_no text;
  v_sold_at timestamptz;
  v_item jsonb;
  v_payment jsonb;
  v_product record;
  v_line_no integer := 0;
  v_quantity numeric(18,3);
  v_unit_price numeric(18,2);
  v_gross numeric(18,2);
  v_item_discount numeric(18,2);
  v_discount_type text;
  v_discount_value numeric(18,4);
  v_item_discounts numeric(18,2) := 0;
  v_subtotal_gross numeric(18,2) := 0;
  v_subtotal_net numeric(18,2) := 0;
  v_transaction_discount numeric(18,2) := 0;
  v_total numeric(18,2);
  v_hpp_total numeric(18,2) := 0;
  v_line_hpp numeric(18,2);
  v_hpp_snapshot numeric(18,6);
  v_stock numeric(18,3);
  v_payment_total numeric(18,2) := 0;
  v_noncash_total numeric(18,2) := 0;
  v_cash_tendered numeric(18,2) := 0;
  v_cash_allocated numeric(18,2) := 0;
  v_paid_amount numeric(18,2);
  v_receivable numeric(18,2);
  v_change numeric(18,2);
  v_payment_status text;
  v_payment_account text;
  v_payment_method text;
  v_payment_amount numeric(18,2);
  v_remaining_cash numeric(18,2);
  v_allocated numeric(18,2);
  v_revenue_account text;
  v_revenue_bases jsonb := '{}'::jsonb;
  v_revenue_account_id uuid;
  v_revenue_base numeric(18,2);
  v_revenue_base_total numeric(18,2) := 0;
  v_revenue_allocated numeric(18,2) := 0;
  v_revenue_credit numeric(18,2);
  v_journal_lines jsonb := '[]'::jsonb;
  v_journal_result jsonb;
  v_journal_id uuid;
  v_customer_name text;
  v_due_date date;
  v_reason text;
  v_discount_audit jsonb := '{}'::jsonb;
  v_original_price numeric(18,2);
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_sale is null or jsonb_typeof(p_sale) <> 'object' then
    raise exception 'Payload transaksi tidak valid.' using errcode = '22023';
  end if;
  if p_sale -> 'items' is null
     or jsonb_typeof(p_sale -> 'items') <> 'array'
     or jsonb_array_length(p_sale -> 'items') = 0 then
    raise exception 'Keranjang tidak boleh kosong.' using errcode = '22023';
  end if;
  if p_sale -> 'payments' is not null
     and jsonb_typeof(p_sale -> 'payments') <> 'array' then
    raise exception 'Daftar pembayaran tidak valid.' using errcode = '22023';
  end if;

  v_sale_id := coalesce(nullif(p_sale ->> 'sale_id', '')::uuid, gen_random_uuid());
  select * into v_existing
  from public.sales
  where store_id = v_store_id and id = v_sale_id;
  if v_existing.id is not null then
    return jsonb_build_object(
      'status', 'OK',
      'idempotent', true,
      'sale_id', v_existing.id,
      'sale_no', v_existing.sale_no,
      'total', v_existing.total,
      'payment_status', v_existing.payment_status,
      'journal_id', v_existing.journal_id
    );
  end if;

  v_sold_at := coalesce(nullif(p_sale ->> 'sold_at', '')::timestamptz, now());
  perform app.require_open_period(v_store_id, v_sold_at::date);

  -- Hitung item, diskon, HPP, dan kebutuhan stok sebelum menulis transaksi.
  for v_item in select value from jsonb_array_elements(p_sale -> 'items') loop
    select * into v_product
    from public.products
    where store_id = v_store_id
      and id = (v_item ->> 'product_id')::uuid
      and is_active and deleted_at is null;
    if v_product.id is null then
      raise exception 'Produk tidak aktif atau tidak ditemukan.' using errcode = '23503';
    end if;

    v_quantity := round(coalesce((v_item ->> 'quantity')::numeric, 0), 3);
    if v_quantity <= 0 then
      raise exception 'Kuantitas harus lebih dari nol.' using errcode = '22023';
    end if;
    v_original_price := v_product.sale_price;
    v_unit_price := round(coalesce((v_item ->> 'unit_price')::numeric, v_original_price), 2);
    if v_unit_price < 0 then
      raise exception 'Harga tidak boleh negatif.' using errcode = '22023';
    end if;
    if v_unit_price <> v_original_price
       and nullif(trim(coalesce(v_item ->> 'price_override_reason', '')), '') is null then
      raise exception 'Alasan override harga wajib diisi untuk %.', v_product.name
        using errcode = '22023';
    end if;

    v_gross := round(v_quantity * v_unit_price, 2);
    v_discount_type := upper(coalesce(v_item #>> '{discount,type}', 'NOMINAL'));
    v_discount_value := coalesce((v_item #>> '{discount,value}')::numeric, 0);
    if v_discount_value < 0 then
      raise exception 'Diskon item tidak boleh negatif.' using errcode = '22023';
    end if;
    if v_discount_type = 'PERCENT' then
      if v_discount_value > 100 then
        raise exception 'Diskon persen item melebihi 100%%.' using errcode = '22023';
      end if;
      v_item_discount := round(v_gross * v_discount_value / 100, 2);
    elsif v_discount_type = 'NOMINAL' then
      v_item_discount := round(v_discount_value, 2);
    else
      raise exception 'Tipe diskon item tidak valid.' using errcode = '22023';
    end if;
    if v_item_discount > v_gross then
      raise exception 'Diskon item melebihi nilai item.' using errcode = '22023';
    end if;

    v_subtotal_gross := v_subtotal_gross + v_gross;
    v_item_discounts := v_item_discounts + v_item_discount;
    v_subtotal_net := v_subtotal_net + v_gross - v_item_discount;

    if v_product.is_stocked then
      perform pg_advisory_xact_lock(hashtextextended(v_store_id::text || ':' || v_product.id::text, 0));
      v_stock := app.current_stock(v_store_id, v_product.id);
      if v_stock < v_quantity then
        if not app.verify_approval_password(
          v_store_id,
          nullif(p_sale #>> '{stock_override,password}', '')
        ) then
          raise exception 'Stok % tidak cukup (tersedia %, diminta %). Override wajib approval.',
            v_product.name, v_stock, v_quantity
            using errcode = '23514';
        end if;
        if nullif(trim(coalesce(p_sale #>> '{stock_override,reason}', '')), '') is null then
          raise exception 'Alasan override stok negatif wajib diisi.' using errcode = '22023';
        end if;
      end if;
    end if;
  end loop;

  v_discount_type := upper(coalesce(p_sale #>> '{discount,type}', 'NOMINAL'));
  v_discount_value := coalesce((p_sale #>> '{discount,value}')::numeric, 0);
  if v_discount_value < 0 then
    raise exception 'Diskon transaksi tidak boleh negatif.' using errcode = '22023';
  end if;
  if v_discount_type = 'PERCENT' then
    if v_discount_value > 100 then
      raise exception 'Diskon persen transaksi melebihi 100%%.' using errcode = '22023';
    end if;
    v_transaction_discount := round(v_subtotal_net * v_discount_value / 100, 2);
  elsif v_discount_type = 'NOMINAL' then
    v_transaction_discount := round(v_discount_value, 2);
  else
    raise exception 'Tipe diskon transaksi tidak valid.' using errcode = '22023';
  end if;
  if v_transaction_discount > v_subtotal_net then
    raise exception 'Diskon transaksi melebihi subtotal net.' using errcode = '22023';
  end if;
  v_total := v_subtotal_net - v_transaction_discount;

  -- Validasi pembayaran aktual. BON bukan penerimaan kas.
  for v_payment in
    select value from jsonb_array_elements(coalesce(p_sale -> 'payments', '[]'::jsonb)) loop
    v_payment_method := upper(coalesce(v_payment ->> 'method', ''));
    v_payment_amount := round(coalesce((v_payment ->> 'amount')::numeric, 0), 2);
    if v_payment_method not in ('TUNAI', 'QRIS', 'GOPAY', 'BANK') then
      raise exception 'Metode pembayaran aktual tidak valid: %.', v_payment_method
        using errcode = '22023';
    end if;
    if v_payment_amount < 0 then
      raise exception 'Nilai pembayaran tidak boleh negatif.' using errcode = '22023';
    end if;
    v_payment_account := coalesce(v_payment ->> 'account_code', '1-100');
    perform 1 from public.coa_accounts
    where store_id = v_store_id
      and code = v_payment_account
      and account_type = 'ASSET'
      and normal_balance = 'DEBIT'
      and is_active and deleted_at is null;
    if not found then
      raise exception 'Akun penerimaan % tidak valid.', v_payment_account using errcode = '23503';
    end if;
    v_payment_total := v_payment_total + v_payment_amount;
    if v_payment_method = 'TUNAI' then
      v_cash_tendered := v_cash_tendered + v_payment_amount;
    else
      v_noncash_total := v_noncash_total + v_payment_amount;
    end if;
  end loop;
  if v_noncash_total > v_total then
    raise exception 'Pembayaran non-tunai tidak boleh melebihi total.' using errcode = '22023';
  end if;
  v_cash_allocated := least(v_cash_tendered, greatest(v_total - v_noncash_total, 0));
  v_receivable := v_total - (v_noncash_total + v_cash_allocated);
  v_change := greatest(v_cash_tendered - greatest(v_total - v_noncash_total, 0), 0);
  -- paid_amount adalah uang yang benar-benar diterima (tender); kembalian dicatat terpisah.
  v_paid_amount := v_payment_total;
  if v_receivable = 0 then
    v_payment_status := 'LUNAS';
  elsif v_payment_total = 0 then
    v_payment_status := 'HUTANG';
  else
    v_payment_status := 'SEBAGIAN';
  end if;

  v_customer_name := nullif(trim(coalesce(p_sale ->> 'customer_name', '')), '');
  v_due_date := nullif(p_sale ->> 'due_date', '')::date;
  if v_receivable > 0 and (v_customer_name is null or v_due_date is null) then
    raise exception 'Nama pelanggan dan jatuh tempo wajib untuk bon/sebagian.'
      using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text || ':sale', 0));
  v_sale_no := 'NT-' || to_char(v_sold_at at time zone 'Asia/Jakarta', 'YYYYMMDD') || '-' ||
    lpad((
      select count(*) + 1 from public.sales
      where store_id = v_store_id
        and sale_no like 'NT-' || to_char(v_sold_at at time zone 'Asia/Jakarta', 'YYYYMMDD') || '-%'
    )::text, 6, '0');

  v_discount_audit := jsonb_build_object(
    'cashier_id', v_actor_id,
    'device_id', v_device_id,
    'recorded_at', now(),
    'item_discount_total', v_item_discounts,
    'transaction_discount', v_transaction_discount,
    'transaction_reason', nullif(trim(coalesce(p_sale #>> '{discount,reason}', '')), ''),
    'approval_required', false
  );

  insert into public.sales(
    id, store_id, sale_no, sold_at, cashier_id, customer_name, status,
    payment_status, subtotal, discount_total, total, paid_amount, change_amount,
    receivable_amount, tendered_amount, due_date, discount_reason,
    discount_audit, note
  ) values (
    v_sale_id,
    v_store_id,
    v_sale_no,
    v_sold_at,
    v_actor_id,
    v_customer_name,
    'POSTED',
    v_payment_status,
    v_subtotal_gross,
    v_item_discounts + v_transaction_discount,
    v_total,
    v_paid_amount,
    v_change,
    v_receivable,
    v_payment_total,
    v_due_date,
    nullif(trim(coalesce(p_sale #>> '{discount,reason}', '')), ''),
    v_discount_audit,
    coalesce(p_sale ->> 'note', '')
  );

  -- Tulis item, stok, dan jurnal dasar penerimaan/revenue.
  for v_item in select value from jsonb_array_elements(p_sale -> 'items') loop
    v_line_no := v_line_no + 1;
    select * into v_product
    from public.products
    where store_id = v_store_id and id = (v_item ->> 'product_id')::uuid;
    v_quantity := round((v_item ->> 'quantity')::numeric, 3);
    v_unit_price := round(coalesce((v_item ->> 'unit_price')::numeric, v_product.sale_price), 2);
    v_gross := round(v_quantity * v_unit_price, 2);
    v_discount_type := upper(coalesce(v_item #>> '{discount,type}', 'NOMINAL'));
    v_discount_value := coalesce((v_item #>> '{discount,value}')::numeric, 0);
    if v_discount_type = 'PERCENT' then
      v_item_discount := round(v_gross * v_discount_value / 100, 2);
    else
      v_item_discount := round(v_discount_value, 2);
    end if;
    v_hpp_snapshot := v_product.moving_average_cost;
    v_line_hpp := round(v_quantity * v_hpp_snapshot, 2);
    if v_product.is_stocked then
      v_hpp_total := v_hpp_total + v_line_hpp;
    else
      v_hpp_snapshot := 0;
      v_line_hpp := 0;
    end if;

    insert into public.sale_items(
      sale_id, store_id, product_id, line_no, product_code, product_name,
      unit_name, quantity, unit_price, discount_amount, line_total,
      hpp_snapshot, margin_snapshot, metadata
    ) values (
      v_sale_id,
      v_store_id,
      v_product.id,
      v_line_no,
      v_product.code,
      v_product.name,
      coalesce(v_item ->> 'unit_name', v_product.base_unit),
      v_quantity,
      v_unit_price,
      v_item_discount,
      v_gross - v_item_discount,
      v_hpp_snapshot,
      (v_gross - v_item_discount) - v_line_hpp,
      jsonb_build_object(
        'original_unit_price', v_product.sale_price,
        'price_override_reason', nullif(trim(coalesce(v_item ->> 'price_override_reason', '')), ''),
        'discount_reason', nullif(trim(coalesce(v_item #>> '{discount,reason}', '')), ''),
        'product_kind', v_product.product_kind
      )
    );

    if v_product.is_stocked then
      insert into public.stock_moves(
        store_id, product_id, move_type, quantity_delta, unit_cost,
        value_delta, reference_type, reference_id, note, occurred_at, created_by
      ) values (
        v_store_id,
        v_product.id,
        'SALE',
        -v_quantity,
        v_hpp_snapshot,
        -v_line_hpp,
        'SALE',
        v_sale_id,
        'Penjualan ' || v_sale_no,
        v_sold_at,
        v_actor_id
      );
    end if;

    v_revenue_account := app.product_revenue_code(v_product.product_kind, v_product.special_config);
    v_revenue_bases := jsonb_set(
      v_revenue_bases,
      array[v_revenue_account],
      to_jsonb(coalesce((v_revenue_bases ->> v_revenue_account)::numeric, 0)
        + v_gross - v_item_discount),
      true
    );
  end loop;

  -- Alokasikan diskon transaksi secara proporsional ke akun pendapatan.
  select coalesce(sum(value::numeric), 0) into v_revenue_base_total
  from jsonb_each_text(v_revenue_bases);
  for v_revenue_account, v_revenue_base in
    select key, value::numeric from jsonb_each_text(v_revenue_bases) order by key loop
    if v_revenue_base = 0 then
      continue;
    end if;
    if v_revenue_base_total = v_revenue_allocated + v_revenue_base
       or v_revenue_base_total = v_revenue_base then
      v_revenue_credit := v_total - v_revenue_allocated;
    else
      v_revenue_credit := round(v_total * v_revenue_base / v_revenue_base_total, 2);
    end if;
    v_revenue_allocated := v_revenue_allocated + v_revenue_credit;
    select id into v_revenue_account_id
    from public.coa_accounts
    where store_id = v_store_id and code = v_revenue_account and is_active;
    if v_revenue_account_id is null then
      raise exception 'Akun pendapatan % belum tersedia.', v_revenue_account using errcode = '23503';
    end if;
    v_journal_lines := v_journal_lines || jsonb_build_array(jsonb_build_object(
      'account_id', v_revenue_account_id,
      'credit', v_revenue_credit,
      'description', 'Pendapatan ' || v_sale_no
    ));
  end loop;

  -- Pembayaran aktual: catat alokasi net, kembalian hanya kas tunai.
  v_remaining_cash := v_cash_allocated;
  for v_payment in
    select value from jsonb_array_elements(coalesce(p_sale -> 'payments', '[]'::jsonb)) loop
    v_payment_method := upper(v_payment ->> 'method');
    v_payment_amount := round(coalesce((v_payment ->> 'amount')::numeric, 0), 2);
    v_payment_account := coalesce(v_payment ->> 'account_code', '1-100');
    if v_payment_method = 'TUNAI' then
      if v_remaining_cash <= 0 then
        v_allocated := 0;
      else
        v_allocated := least(v_payment_amount, v_remaining_cash);
        v_remaining_cash := v_remaining_cash - v_allocated;
      end if;
    else
      v_allocated := v_payment_amount;
    end if;
    if v_allocated <= 0 and v_payment_amount <= 0 then
      continue;
    end if;
    insert into public.sale_payments(
      sale_id, store_id, payment_method, account_code, amount,
      tendered_amount, reference
    ) values (
      v_sale_id,
      v_store_id,
      v_payment_method,
      v_payment_account,
      v_allocated,
      v_payment_amount,
      nullif(v_payment ->> 'reference', '')
    );
    if v_allocated > 0 then
      v_journal_lines := v_journal_lines || jsonb_build_array(jsonb_build_object(
        'account_code', v_payment_account,
        'debit', v_allocated,
        'description', 'Penerimaan ' || v_payment_method || ' ' || v_sale_no
      ));
    end if;
  end loop;

  if v_receivable > 0 then
    v_journal_lines := v_journal_lines || jsonb_build_array(jsonb_build_object(
      'account_code', '1-110',
      'debit', v_receivable,
      'description', 'Piutang ' || v_customer_name || ' ' || v_sale_no
    ));
    insert into public.receivables(
      store_id, sale_id, source_type, invoice_no, customer_name,
      principal, paid_amount, due_date, note
    ) values (
      v_store_id,
      v_sale_id,
      'SALE',
      v_sale_no,
      v_customer_name,
      v_receivable,
      0,
      v_due_date,
      coalesce(p_sale ->> 'note', '')
    );
  end if;

  if v_hpp_total > 0 then
    v_journal_lines := v_journal_lines || jsonb_build_array(
      jsonb_build_object(
        'account_code', '5-100',
        'debit', v_hpp_total,
        'description', 'HPP ' || v_sale_no
      ),
      jsonb_build_object(
        'account_code', '1-200',
        'credit', v_hpp_total,
        'description', 'Persediaan keluar ' || v_sale_no
      )
    );
  end if;

  v_journal_result := app.post_journal_entry_internal(
    v_store_id,
    v_actor_id,
    v_journal_lines,
    'SALE',
    v_sale_id,
    'Penjualan ' || v_sale_no,
    v_sold_at::date,
    null,
    null,
    null
  );
  v_journal_id := (v_journal_result ->> 'journal_id')::uuid;
  update public.sales set journal_id = v_journal_id where id = v_sale_id;
  update public.sale_payments
    set journal_id = v_journal_id
  where sale_id = v_sale_id;

  perform app.write_audit(
    v_store_id,
    v_actor_id,
    v_device_id,
    'SALE_POSTED',
    'sale',
    v_sale_id,
    null,
    null,
    jsonb_build_object(
      'sale_no', v_sale_no,
      'total', v_total,
      'item_discount', v_item_discounts,
      'transaction_discount', v_transaction_discount,
      'payment_status', v_payment_status,
      'hpp', v_hpp_total
    ),
    jsonb_build_object(
      'stock_override', coalesce((p_sale #>> '{stock_override,reason}') is not null, false),
      'discount_reason', p_sale #>> '{discount,reason}'
    )
  );

  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'sale_id', v_sale_id,
    'sale_no', v_sale_no,
    'subtotal', v_subtotal_gross,
    'discount_total', v_item_discounts + v_transaction_discount,
    'total', v_total,
    'paid_amount', v_paid_amount,
    'change_amount', v_change,
    'receivable_amount', v_receivable,
    'payment_status', v_payment_status,
    'hpp_total', v_hpp_total,
    'journal_id', v_journal_id
  );
end;
$$;

create or replace function public.void_sale(
  p_sale_id uuid,
  p_reason text,
  p_approval_password text,
  p_void_date date default current_date
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_sale record;
  v_reversal jsonb;
  v_journal_id uuid;
  v_item record;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if nullif(trim(coalesce(p_reason, '')), '') is null then
    raise exception 'Alasan void wajib diisi.' using errcode = '22023';
  end if;
  perform app.require_approval(v_store_id, p_approval_password, 'void penjualan');

  select * into v_sale
  from public.sales
  where store_id = v_store_id and id = p_sale_id
  for update;
  if v_sale.id is null then
    raise exception 'Penjualan tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_sale.status = 'VOID' then
    return jsonb_build_object('status', 'ALREADY_VOID', 'sale_id', v_sale.id);
  end if;

  v_reversal := app.post_journal_entry_internal(
    v_store_id,
    app.current_user_id(),
    (select jsonb_agg(jsonb_build_object(
      'account_id', line.account_id,
      'debit', line.credit,
      'credit', line.debit,
      'description', 'Void: ' || line.description
    ) order by line.line_no)
     from public.journal_lines line
     where line.journal_id = v_sale.journal_id),
    'SALE_REVERSAL',
    v_sale.id,
    'Void ' || v_sale.sale_no,
    p_void_date,
    trim(p_reason),
    null,
    v_sale.journal_id
  );
  v_journal_id := (v_reversal ->> 'journal_id')::uuid;

  for v_item in
    select product_id, quantity, hpp_snapshot
    from public.sale_items
    where sale_id = v_sale.id and store_id = v_store_id
      and product_id is not null
  loop
    insert into public.stock_moves(
      store_id, product_id, move_type, quantity_delta, unit_cost,
      value_delta, reference_type, reference_id, note, created_by
    ) values (
      v_store_id,
      v_item.product_id,
      'SALE_VOID',
      v_item.quantity,
      v_item.hpp_snapshot,
      round(v_item.quantity * v_item.hpp_snapshot, 2),
      'SALE_VOID',
      v_sale.id,
      'Pemulihan stok void ' || v_sale.sale_no,
      app.current_user_id()
    );
  end loop;

  update public.receivables
    set status = 'VOID', updated_at = now()
  where store_id = v_store_id and sale_id = v_sale.id and status <> 'PAID';
  update public.sales
    set status = 'VOID',
        voided_at = now(),
        void_reason = trim(p_reason),
        void_approval_by = app.current_user_id(),
        updated_at = now()
  where id = v_sale.id;

  perform app.write_audit(
    v_store_id,
    app.current_user_id(),
    app.current_device_id(),
    'SALE_VOID',
    'sale',
    v_sale.id,
    trim(p_reason),
    jsonb_build_object('status', v_sale.status, 'total', v_sale.total),
    jsonb_build_object('status', 'VOID', 'reversal_journal_id', v_journal_id),
    '{}'::jsonb
  );

  return jsonb_build_object(
    'status', 'OK',
    'sale_id', v_sale.id,
    'reversal_journal_id', v_journal_id
  );
end;
$$;

grant execute on function public.complete_sale(jsonb) to authenticated;
grant execute on function public.void_sale(uuid, text, text, date) to authenticated;
revoke all on function public.complete_sale(jsonb) from anon;
revoke all on function public.void_sale(uuid, text, text, date) from anon;