-- P10: restok tunai moving-average HPP, opname, dan kartu stok.

alter table public.purchases add column if not exists client_request_id uuid;
create unique index if not exists purchases_client_request_unique_idx
  on public.purchases(store_id, client_request_id)
  where client_request_id is not null;
alter table public.opnames add column if not exists client_request_id uuid;
create unique index if not exists opnames_client_request_unique_idx
  on public.opnames(store_id, client_request_id)
  where client_request_id is not null;

create or replace function app.next_document_no(
  p_store_id uuid,
  p_prefix text,
  p_date date,
  p_table text
)
returns text
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_count integer;
  v_pattern text := p_prefix || '-' || to_char(p_date, 'YYYYMMDD') || '-%';
begin
  perform pg_advisory_xact_lock(
    hashtextextended(p_store_id::text || ':' || p_prefix, 0)
  );
  if p_table = 'PURCHASE' then
    select count(*) into v_count from public.purchases
    where store_id = p_store_id and purchase_no like v_pattern;
  elsif p_table = 'OPNAME' then
    select count(*) into v_count from public.opnames
    where store_id = p_store_id and opname_no like v_pattern;
  else
    raise exception 'Jenis nomor dokumen tidak dikenal.' using errcode = '22023';
  end if;
  return p_prefix || '-' || to_char(p_date, 'YYYYMMDD') || '-' || lpad((v_count + 1)::text, 6, '0');
end;
$$;
revoke all on function app.next_document_no(uuid, text, date, text) from public, anon, authenticated;

create or replace function public.record_purchase(
  p_purchase jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_actor_id uuid := app.current_user_id();
  v_purchase_id uuid;
  v_existing record;
  v_no text;
  v_at timestamptz;
  v_payment_account text;
  v_payment_account_id uuid;
  v_inventory_id uuid;
  v_item jsonb;
  v_product record;
  v_line_no integer := 0;
  v_quantity numeric(18,3);
  v_unit_cost numeric(18,6);
  v_line_total numeric(18,2);
  v_current_quantity numeric(18,3);
  v_cost_before numeric(18,6);
  v_cost_after numeric(18,6);
  v_total numeric(18,2) := 0;
  v_journal jsonb;
  v_journal_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_purchase is null or jsonb_typeof(p_purchase) <> 'object' then
    raise exception 'Payload pembelian tidak valid.' using errcode = '22023';
  end if;
  if p_purchase -> 'items' is null
     or jsonb_typeof(p_purchase -> 'items') <> 'array'
     or jsonb_array_length(p_purchase -> 'items') = 0 then
    raise exception 'Item pembelian tidak boleh kosong.' using errcode = '22023';
  end if;

  v_purchase_id := coalesce(nullif(p_purchase ->> 'purchase_id', '')::uuid, gen_random_uuid());
  select * into v_existing from public.purchases
  where store_id = v_store_id and id = v_purchase_id;
  if v_existing.id is not null then
    return jsonb_build_object(
      'status', 'OK',
      'idempotent', true,
      'purchase_id', v_existing.id,
      'purchase_no', v_existing.purchase_no,
      'total', v_existing.total,
      'journal_id', v_existing.journal_id
    );
  end if;

  v_at := coalesce(nullif(p_purchase ->> 'purchased_at', '')::timestamptz, now());
  v_payment_account := coalesce(p_purchase ->> 'payment_account_code', '1-100');
  if v_payment_account not in ('1-100', '1-101', '1-105') then
    raise exception 'Sumber pembayaran restok harus Kas, GoPay, atau Bank.' using errcode = '22023';
  end if;
  perform app.require_open_period(v_store_id, v_at::date);
  v_payment_account_id := app.require_asset_account(v_store_id, v_payment_account);
  select id into v_inventory_id from public.coa_accounts
  where store_id = v_store_id and code = '1-200' and is_active;
  if v_inventory_id is null then
    raise exception 'Akun persediaan 1-200 tidak tersedia.' using errcode = '23503';
  end if;

  for v_item in select value from jsonb_array_elements(p_purchase -> 'items') loop
    select * into v_product from public.products
    where store_id = v_store_id
      and id = (v_item ->> 'product_id')::uuid
      and is_active and deleted_at is null;
    if v_product.id is null or not v_product.is_stocked then
      raise exception 'Produk stok tidak ditemukan atau bukan produk stok.' using errcode = '23503';
    end if;
    v_quantity := round(coalesce((v_item ->> 'quantity')::numeric, 0), 3);
    v_unit_cost := round(coalesce((v_item ->> 'unit_cost')::numeric, -1), 6);
    if v_quantity <= 0 or v_unit_cost < 0 then
      raise exception 'Kuantitas/harga pokok pembelian tidak valid.' using errcode = '22023';
    end if;
    v_total := v_total + round(v_quantity * v_unit_cost, 2);
  end loop;

  v_no := app.next_document_no(v_store_id, 'PB', v_at::date, 'PURCHASE');
  insert into public.purchases(
    id, store_id, purchase_no, purchased_at, payment_account_code,
    total, note_drive_file_id, created_by, client_request_id
  ) values (
    v_purchase_id,
    v_store_id,
    v_no,
    v_at,
    v_payment_account,
    v_total,
    nullif(p_purchase ->> 'note_drive_file_id', '')::uuid,
    v_actor_id,
    v_purchase_id
  );

  for v_item in select value from jsonb_array_elements(p_purchase -> 'items') loop
    v_line_no := v_line_no + 1;
    select * into v_product from public.products
    where store_id = v_store_id and id = (v_item ->> 'product_id')::uuid
    for update;
    v_quantity := round((v_item ->> 'quantity')::numeric, 3);
    v_unit_cost := round((v_item ->> 'unit_cost')::numeric, 6);
    v_line_total := round(v_quantity * v_unit_cost, 2);
    v_current_quantity := app.current_stock(v_store_id, v_product.id);
    v_cost_before := v_product.moving_average_cost;
    if v_current_quantity + v_quantity <= 0 or v_current_quantity <= 0 then
      v_cost_after := v_unit_cost;
    else
      v_cost_after := round(
        (v_current_quantity * v_cost_before + v_quantity * v_unit_cost)
        / (v_current_quantity + v_quantity),
        6
      );
    end if;

    insert into public.purchase_items(
      purchase_id, store_id, product_id, line_no, quantity, unit_cost,
      line_total, cost_before, cost_after
    ) values (
      v_purchase_id,
      v_store_id,
      v_product.id,
      v_line_no,
      v_quantity,
      v_unit_cost,
      v_line_total,
      v_cost_before,
      v_cost_after
    );
    insert into public.stock_moves(
      store_id, product_id, move_type, quantity_delta, unit_cost,
      value_delta, reference_type, reference_id, note, occurred_at, created_by
    ) values (
      v_store_id,
      v_product.id,
      'PURCHASE',
      v_quantity,
      v_unit_cost,
      v_line_total,
      'PURCHASE',
      v_purchase_id,
      'Restok ' || v_no,
      v_at,
      v_actor_id
    );
    update public.products
      set moving_average_cost = v_cost_after, updated_at = now()
    where id = v_product.id;
  end loop;

  v_journal := app.post_journal_entry_internal(
    v_store_id,
    v_actor_id,
    jsonb_build_array(
      jsonb_build_object(
        'account_id', v_inventory_id,
        'debit', v_total,
        'description', 'Persediaan masuk ' || v_no
      ),
      jsonb_build_object(
        'account_id', v_payment_account_id,
        'credit', v_total,
        'description', 'Pembayaran ' || v_no
      )
    ),
    'PURCHASE',
    v_purchase_id,
    'Restok tunai ' || v_no,
    v_at::date,
    null,
    null,
    null
  );
  v_journal_id := (v_journal ->> 'journal_id')::uuid;
  update public.purchases set journal_id = v_journal_id where id = v_purchase_id;
  perform app.write_audit(
    v_store_id, v_actor_id, app.current_device_id(),
    'PURCHASE_POSTED', 'purchase', v_purchase_id, null, null,
    jsonb_build_object('purchase_no', v_no, 'total', v_total, 'payment', v_payment_account),
    '{}'::jsonb
  );
  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'purchase_id', v_purchase_id,
    'purchase_no', v_no,
    'total', v_total,
    'journal_id', v_journal_id
  );
end;
$$;

create or replace function public.create_opname(
  p_opname jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_actor_id uuid := app.current_user_id();
  v_opname_id uuid := coalesce(nullif(p_opname ->> 'opname_id', '')::uuid, gen_random_uuid());
  v_existing record;
  v_date date := coalesce(nullif(p_opname ->> 'opname_date', '')::date, current_date);
  v_type text := upper(coalesce(p_opname ->> 'opname_type', 'AD_HOC'));
  v_no text;
  v_item jsonb;
  v_product record;
  v_physical numeric(18,3);
  v_system numeric(18,3);
  v_cost numeric(18,6);
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if v_type not in ('DAILY', 'MONTH_START', 'AD_HOC') then
    raise exception 'Tipe opname tidak valid.' using errcode = '22023';
  end if;
  if p_opname -> 'items' is null
     or jsonb_typeof(p_opname -> 'items') <> 'array'
     or jsonb_array_length(p_opname -> 'items') = 0 then
    raise exception 'Item opname tidak boleh kosong.' using errcode = '22023';
  end if;
  select * into v_existing from public.opnames
  where store_id = v_store_id and id = v_opname_id;
  if v_existing.id is not null then
    return jsonb_build_object(
      'status', 'OK', 'idempotent', true, 'opname_id', v_existing.id,
      'opname_no', v_existing.opname_no, 'status_opname', v_existing.status
    );
  end if;

  v_no := app.next_document_no(v_store_id, 'OP', v_date, 'OPNAME');
  insert into public.opnames(
    id, store_id, opname_no, opname_type, opname_date, status,
    reason, news_drive_file_id, created_by, client_request_id
  ) values (
    v_opname_id,
    v_store_id,
    v_no,
    v_type,
    v_date,
    'DRAFT',
    nullif(trim(coalesce(p_opname ->> 'reason', '')), ''),
    nullif(p_opname ->> 'news_drive_file_id', '')::uuid,
    v_actor_id,
    v_opname_id
  );

  for v_item in select value from jsonb_array_elements(p_opname -> 'items') loop
    select * into v_product from public.products
    where store_id = v_store_id and id = (v_item ->> 'product_id')::uuid
      and is_stocked and is_active and deleted_at is null;
    if v_product.id is null then
      raise exception 'Produk opname tidak valid.' using errcode = '23503';
    end if;
    v_physical := round(coalesce((v_item ->> 'physical_quantity')::numeric, -1), 3);
    if v_physical < 0 then
      raise exception 'Stok fisik tidak boleh negatif.' using errcode = '22023';
    end if;
    v_system := app.current_stock(v_store_id, v_product.id);
    v_cost := v_product.moving_average_cost;
    insert into public.opname_items(
      opname_id, store_id, product_id, system_quantity,
      physical_quantity, unit_cost, difference_value, reason
    ) values (
      v_opname_id,
      v_store_id,
      v_product.id,
      v_system,
      v_physical,
      v_cost,
      round((v_physical - v_system) * v_cost, 2),
      nullif(trim(coalesce(v_item ->> 'reason', '')), '')
    );
  end loop;

  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'opname_id', v_opname_id,
    'opname_no', v_no,
    'status_opname', 'DRAFT'
  );
end;
$$;

create or replace function public.post_opname(p_opname_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_actor_id uuid := app.current_user_id();
  v_opname record;
  v_item record;
  v_positive numeric(18,2) := 0;
  v_negative numeric(18,2) := 0;
  v_inventory_id uuid;
  v_gain_id uuid;
  v_loss_id uuid;
  v_journal_lines jsonb := '[]'::jsonb;
  v_journal jsonb;
  v_journal_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select * into v_opname from public.opnames
  where store_id = v_store_id and id = p_opname_id
  for update;
  if v_opname.id is null then
    raise exception 'Opname tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_opname.status = 'POSTED' then
    return jsonb_build_object(
      'status', 'OK', 'idempotent', true, 'opname_id', v_opname.id,
      'journal_id', v_opname.journal_id
    );
  end if;
  if nullif(trim(coalesce(v_opname.reason, '')), '') is null then
    raise exception 'Alasan opname wajib diisi sebelum posting.' using errcode = '22023';
  end if;
  perform app.require_open_period(v_store_id, v_opname.opname_date);

  for v_item in
    select * from public.opname_items
    where opname_id = v_opname.id and store_id = v_store_id
  loop
    if v_item.difference_quantity > 0 then
      v_positive := v_positive + v_item.difference_value;
      insert into public.stock_moves(
        store_id, product_id, move_type, quantity_delta, unit_cost,
        value_delta, reference_type, reference_id, note, occurred_at, created_by
      ) values (
        v_store_id, v_item.product_id, 'OPNAME_IN', v_item.difference_quantity,
        v_item.unit_cost, v_item.difference_value, 'OPNAME', v_opname.id,
        'Selisih lebih opname', v_opname.opname_date, v_actor_id
      );
    elsif v_item.difference_quantity < 0 then
      v_negative := v_negative + abs(v_item.difference_value);
      insert into public.stock_moves(
        store_id, product_id, move_type, quantity_delta, unit_cost,
        value_delta, reference_type, reference_id, note, occurred_at, created_by
      ) values (
        v_store_id, v_item.product_id, 'OPNAME_OUT', v_item.difference_quantity,
        v_item.unit_cost, v_item.difference_value, 'OPNAME', v_opname.id,
        'Selisih kurang opname', v_opname.opname_date, v_actor_id
      );
    end if;
  end loop;

  if v_positive = 0 and v_negative = 0 then
    update public.opnames
      set status = 'POSTED', posted_at = now()
    where id = v_opname.id;
    return jsonb_build_object(
      'status', 'OK', 'opname_id', v_opname.id, 'journal_id', null,
      'positive', 0, 'negative', 0
    );
  end if;

  select id into v_inventory_id from public.coa_accounts
  where store_id = v_store_id and code = '1-200';
  select id into v_gain_id from public.coa_accounts
  where store_id = v_store_id and code = '4-900';
  select id into v_loss_id from public.coa_accounts
  where store_id = v_store_id and code = '5-200';

  if v_positive > 0 then
    v_journal_lines := v_journal_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_inventory_id, 'debit', v_positive),
      jsonb_build_object('account_id', v_gain_id, 'credit', v_positive)
    );
  end if;
  if v_negative > 0 then
    v_journal_lines := v_journal_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_loss_id, 'debit', v_negative),
      jsonb_build_object('account_id', v_inventory_id, 'credit', v_negative)
    );
  end if;

  v_journal := app.post_journal_entry_internal(
    v_store_id, v_actor_id, v_journal_lines, 'OPNAME', v_opname.id,
    'Opname ' || v_opname.opname_no, v_opname.opname_date,
    v_opname.reason, null, null
  );
  v_journal_id := (v_journal ->> 'journal_id')::uuid;
  update public.opnames
    set status = 'POSTED', journal_id = v_journal_id, posted_at = now()
  where id = v_opname.id;
  perform app.write_audit(
    v_store_id, v_actor_id, app.current_device_id(),
    'OPNAME_POSTED', 'opname', v_opname.id, v_opname.reason, null,
    jsonb_build_object('positive', v_positive, 'negative', v_negative),
    '{}'::jsonb
  );
  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'opname_id', v_opname.id,
    'journal_id', v_journal_id,
    'positive', v_positive,
    'negative', v_negative
  );
end;
$$;

create or replace function public.get_stock_levels(p_low_only boolean default false)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_result jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'product_id', product.id,
    'code', product.code,
    'name', product.name,
    'quantity', stock.quantity,
    'minimum_stock', product.minimum_stock,
    'moving_average_cost', product.moving_average_cost,
    'valuation', round(stock.quantity * product.moving_average_cost, 2),
    'low_stock', stock.quantity <= product.minimum_stock
  ) order by product.code), '[]'::jsonb)
  into v_result
  from public.products product
  cross join lateral (
    select app.current_stock(v_store_id, product.id) as quantity
  ) stock
  where product.store_id = v_store_id
    and product.is_stocked
    and product.is_active
    and product.deleted_at is null
    and (not p_low_only or stock.quantity <= product.minimum_stock);
  return v_result;
end;
$$;

grant execute on function public.record_purchase(jsonb) to authenticated;
grant execute on function public.create_opname(jsonb) to authenticated;
grant execute on function public.post_opname(uuid) to authenticated;
grant execute on function public.get_stock_levels(boolean) to authenticated;