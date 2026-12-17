-- P9: GoPay tunggal, beban manual, penerimaan lain, modal, transfer, dan rekonsiliasi.

alter table public.cash_transactions add column if not exists client_request_id uuid;
create unique index if not exists cash_transactions_client_request_unique_idx
  on public.cash_transactions(store_id, client_request_id)
  where client_request_id is not null;

create or replace function app.next_cash_transaction_no(p_store_id uuid, p_date date)
returns text
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  perform pg_advisory_xact_lock(hashtextextended(p_store_id::text || ':cash', 0));
  return 'KAS-' || to_char(p_date, 'YYYYMMDD') || '-' || lpad((
    select count(*) + 1
    from public.cash_transactions
    where store_id = p_store_id
      and transaction_no like 'KAS-' || to_char(p_date, 'YYYYMMDD') || '-%'
  )::text, 6, '0');
end;
$$;
revoke all on function app.next_cash_transaction_no(uuid, date) from public, anon, authenticated;

create or replace function app.require_asset_account(
  p_store_id uuid,
  p_code text
)
returns uuid
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_id uuid;
begin
  select id into v_id
  from public.coa_accounts
  where store_id = p_store_id
    and code = p_code
    and account_type = 'ASSET'
    and normal_balance = 'DEBIT'
    and is_active and deleted_at is null;
  if v_id is null then
    raise exception 'Akun kas/bank/GoPay % tidak valid.', p_code using errcode = '23503';
  end if;
  return v_id;
end;
$$;
revoke all on function app.require_asset_account(uuid, text) from public, anon, authenticated;

create or replace function app.insert_cash_transaction(
  p_store_id uuid,
  p_actor_id uuid,
  p_type text,
  p_at timestamptz,
  p_from text,
  p_to text,
  p_amount numeric,
  p_category text,
  p_description text,
  p_reason text,
  p_reference text,
  p_client_request_id uuid,
  p_journal_id uuid
)
returns uuid
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_id uuid;
begin
  insert into public.cash_transactions(
    store_id, transaction_no, transaction_type, transaction_at,
    from_account_code, to_account_code, amount, category, description,
    reason, reference, journal_id, created_by, client_request_id
  ) values (
    p_store_id,
    app.next_cash_transaction_no(p_store_id, p_at::date),
    p_type,
    p_at,
    p_from,
    p_to,
    p_amount,
    coalesce(p_category, ''),
    coalesce(p_description, ''),
    p_reason,
    p_reference,
    p_journal_id,
    p_actor_id,
    p_client_request_id
  )
  returning id into v_id;
  return v_id;
end;
$$;
revoke all on function app.insert_cash_transaction(uuid, uuid, text, timestamptz, text, text, numeric, text, text, text, text, uuid, uuid)
  from public, anon, authenticated;

create or replace function public.record_cash_transaction(
  p_transaction_type text,
  p_amount numeric,
  p_from_account_code text,
  p_to_account_code text,
  p_category text,
  p_description text,
  p_transaction_at timestamptz,
  p_reason text default null,
  p_reference text default null,
  p_client_request_id uuid default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_actor_id uuid := app.current_user_id();
  v_type text := upper(trim(coalesce(p_transaction_type, '')));
  v_amount numeric(18,2) := round(coalesce(p_amount, 0), 2);
  v_at timestamptz := coalesce(p_transaction_at, now());
  v_debit_code text;
  v_credit_code text;
  v_debit_id uuid;
  v_credit_id uuid;
  v_journal jsonb;
  v_journal_id uuid;
  v_id uuid;
  v_existing uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if v_amount <= 0 then
    raise exception 'Nominal transaksi harus lebih dari nol.' using errcode = '22023';
  end if;
  if v_type not in ('EXPENSE', 'OTHER_INCOME', 'CAPITAL_IN', 'CAPITAL_OUT', 'TRANSFER') then
    raise exception 'Jenis transaksi kas tidak valid.' using errcode = '22023';
  end if;
  if p_client_request_id is not null then
    select id into v_existing from public.cash_transactions
    where store_id = v_store_id and client_request_id = p_client_request_id;
    if v_existing is not null then
      return jsonb_build_object('status', 'OK', 'idempotent', true, 'transaction_id', v_existing);
    end if;
  end if;
  perform app.require_open_period(v_store_id, v_at::date);

  if v_type = 'EXPENSE' then
    v_debit_id := app.require_asset_account(v_store_id, p_from_account_code);
    select id into v_credit_id from public.coa_accounts
    where store_id = v_store_id and code = p_to_account_code
      and account_type = 'EXPENSE' and is_active and deleted_at is null;
    if v_credit_id is null then
      raise exception 'Akun beban tidak valid.' using errcode = '23503';
    end if;
    if p_to_account_code in ('5-100', '5-200', '5-301', '5-601', '5-701') then
      raise exception 'Akun tersebut diposting otomatis oleh modul terkait.' using errcode = '22023';
    end if;
    v_debit_code := p_to_account_code;
    v_credit_code := p_from_account_code;
    -- Tukar sisi: beban menjadi debit.
    v_debit_id := v_credit_id;
    v_credit_id := app.require_asset_account(v_store_id, p_from_account_code);
  elsif v_type = 'OTHER_INCOME' then
    v_debit_id := app.require_asset_account(v_store_id, p_from_account_code);
    if p_to_account_code <> '4-900' then
      raise exception 'Penerimaan lain memakai akun 4-900.' using errcode = '22023';
    end if;
    select id into v_credit_id from public.coa_accounts
    where store_id = v_store_id and code = '4-900' and is_active;
    v_debit_code := p_from_account_code;
    v_credit_code := '4-900';
  elsif v_type = 'CAPITAL_IN' then
    v_debit_id := app.require_asset_account(v_store_id, p_from_account_code);
    select id into v_credit_id from public.coa_accounts
    where store_id = v_store_id and code = '3-101' and is_active;
    v_debit_code := p_from_account_code;
    v_credit_code := '3-101';
  elsif v_type = 'CAPITAL_OUT' then
    select id into v_debit_id from public.coa_accounts
    where store_id = v_store_id and code = '3-200' and is_active;
    v_credit_id := app.require_asset_account(v_store_id, p_from_account_code);
    v_debit_code := '3-200';
    v_credit_code := p_from_account_code;
  else
    if p_from_account_code = p_to_account_code then
      raise exception 'Akun asal dan tujuan transfer harus berbeda.' using errcode = '22023';
    end if;
    v_credit_id := app.require_asset_account(v_store_id, p_from_account_code);
    v_debit_id := app.require_asset_account(v_store_id, p_to_account_code);
    v_debit_code := p_to_account_code;
    v_credit_code := p_from_account_code;
  end if;

  if v_debit_id is null or v_credit_id is null then
    raise exception 'Akun jurnal transaksi tidak lengkap.' using errcode = '23503';
  end if;
  v_journal := app.post_journal_entry_internal(
    v_store_id,
    v_actor_id,
    jsonb_build_array(
      jsonb_build_object('account_id', v_debit_id, 'debit', v_amount, 'description', p_description),
      jsonb_build_object('account_id', v_credit_id, 'credit', v_amount, 'description', p_description)
    ),
    'CASH_' || v_type,
    p_client_request_id,
    coalesce(nullif(trim(p_description), ''), v_type),
    v_at::date,
    p_reason,
    null,
    null
  );
  v_journal_id := (v_journal ->> 'journal_id')::uuid;
  v_id := app.insert_cash_transaction(
    v_store_id, v_actor_id, v_type, v_at,
    case when v_type = 'EXPENSE' then p_from_account_code else p_from_account_code end,
    case when v_type = 'EXPENSE' then p_to_account_code else p_to_account_code end,
    v_amount, p_category, p_description, p_reason, p_reference,
    p_client_request_id, v_journal_id
  );
  perform app.write_audit(
    v_store_id, v_actor_id, app.current_device_id(),
    'CASH_' || v_type, 'cash_transaction', v_id, p_reason,
    null,
    jsonb_build_object('amount', v_amount, 'debit', v_debit_code, 'credit', v_credit_code),
    '{}'::jsonb
  );
  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'transaction_id', v_id,
    'journal_id', v_journal_id,
    'debit_account', v_debit_code,
    'credit_account', v_credit_code
  );
end;
$$;

create or replace function public.record_gopay_topup(
  p_amount numeric,
  p_admin numeric,
  p_source_account_code text,
  p_transaction_at timestamptz,
  p_note text default null,
  p_client_request_id uuid default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_actor_id uuid := app.current_user_id();
  v_amount numeric(18,2) := round(coalesce(p_amount, 0), 2);
  v_admin numeric(18,2) := round(coalesce(p_admin, 0), 2);
  v_at timestamptz := coalesce(p_transaction_at, now());
  v_gopay_id uuid;
  v_source_id uuid;
  v_admin_id uuid;
  v_journal jsonb;
  v_journal_id uuid;
  v_topup_id uuid;
  v_admin_tx_id uuid;
  v_existing uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if v_amount <= 0 or v_admin < 0 then
    raise exception 'Nominal top-up/admin GoPay tidak valid.' using errcode = '22023';
  end if;
  if p_source_account_code not in ('1-100', '1-105') then
    raise exception 'Sumber top-up GoPay harus Kas atau Bank.' using errcode = '22023';
  end if;
  if p_client_request_id is not null then
    select id into v_existing from public.cash_transactions
    where store_id = v_store_id and client_request_id = p_client_request_id;
    if v_existing is not null then
      return jsonb_build_object('status', 'OK', 'idempotent', true, 'transaction_id', v_existing);
    end if;
  end if;
  perform app.require_open_period(v_store_id, v_at::date);
  v_gopay_id := app.require_asset_account(v_store_id, '1-101');
  v_source_id := app.require_asset_account(v_store_id, p_source_account_code);
  select id into v_admin_id from public.coa_accounts
  where store_id = v_store_id and code = '5-311' and is_active;

  v_journal := app.post_journal_entry_internal(
    v_store_id,
    v_actor_id,
    case when v_admin > 0 then jsonb_build_array(
      jsonb_build_object('account_id', v_gopay_id, 'debit', v_amount, 'description', 'Top-up GoPay'),
      jsonb_build_object('account_id', v_admin_id, 'debit', v_admin, 'description', 'Admin top-up GoPay'),
      jsonb_build_object(
        'account_id', v_source_id,
        'credit', v_amount + v_admin,
        'description', 'Sumber top-up GoPay'
      )
    ) else jsonb_build_array(
      jsonb_build_object('account_id', v_gopay_id, 'debit', v_amount, 'description', 'Top-up GoPay'),
      jsonb_build_object(
        'account_id', v_source_id,
        'credit', v_amount,
        'description', 'Sumber top-up GoPay'
      )
    ) end,
    'GOPAY_TOPUP',
    p_client_request_id,
    'Top-up GoPay',
    v_at::date,
    p_note,
    null,
    null
  );
  v_journal_id := (v_journal ->> 'journal_id')::uuid;
  v_topup_id := app.insert_cash_transaction(
    v_store_id, v_actor_id, 'GOPAY_TOPUP', v_at,
    p_source_account_code, '1-101', v_amount, 'GoPay',
    'Top-up GoPay', p_note, null, p_client_request_id, v_journal_id
  );
  if v_admin > 0 then
    v_admin_tx_id := app.insert_cash_transaction(
      v_store_id, v_actor_id, 'GOPAY_ADMIN', v_at,
      p_source_account_code, '5-311', v_admin, 'Admin Bank/Top-up',
      'Admin top-up GoPay', p_note, null, null, v_journal_id
    );
  end if;
  return jsonb_build_object(
    'status', 'OK',
    'transaction_id', v_topup_id,
    'admin_transaction_id', v_admin_tx_id,
    'journal_id', v_journal_id
  );
end;
$$;

create or replace function public.get_account_balance(
  p_account_code text,
  p_as_of date default current_date
)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_account record;
  v_debit numeric(18,2);
  v_credit numeric(18,2);
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select id, normal_balance into v_account
  from public.coa_accounts
  where store_id = v_store_id and code = p_account_code;
  if v_account.id is null then
    raise exception 'Akun tidak ditemukan.' using errcode = 'P0002';
  end if;
  select
    coalesce(sum(line.debit), 0),
    coalesce(sum(line.credit), 0)
  into v_debit, v_credit
  from public.journal_lines line
  join public.journals journal on journal.id = line.journal_id
  where line.store_id = v_store_id
    and line.account_id = v_account.id
    and journal.posted_at is not null
    and journal.journal_date <= p_as_of;
  return jsonb_build_object(
    'account_code', p_account_code,
    'as_of', p_as_of,
    'debit', v_debit,
    'credit', v_credit,
    'balance', case when v_account.normal_balance = 'DEBIT'
      then v_debit - v_credit else v_credit - v_debit end
  );
end;
$$;

create or replace function public.record_gopay_reconciliation(
  p_statement_start date,
  p_statement_end date,
  p_statement_balance numeric,
  p_reason text,
  p_client_request_id uuid default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_period_id uuid;
  v_system numeric(18,2);
  v_statement numeric(18,2) := round(coalesce(p_statement_balance, 0), 2);
  v_difference numeric(18,2);
  v_journal_id uuid;
  v_gopay_id uuid;
  v_other_id uuid;
  v_id uuid;
  v_existing record;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_statement_end < p_statement_start then
    raise exception 'Rentang mutasi GoPay tidak valid.' using errcode = '22023';
  end if;
  if nullif(trim(coalesce(p_reason, '')), '') is null then
    raise exception 'Alasan rekonsiliasi wajib diisi.' using errcode = '22023';
  end if;
  v_period_id := app.require_open_period(v_store_id, p_statement_end);
  v_system := (public.get_account_balance('1-101', p_statement_end) ->> 'balance')::numeric;
  v_difference := v_statement - v_system;
  if v_difference <> 0 then
    v_gopay_id := app.require_asset_account(v_store_id, '1-101');
    select id into v_other_id from public.coa_accounts
    where store_id = v_store_id
      and code = case when v_difference > 0 then '4-900' else '5-900' end;
    v_journal_id := (app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      case when v_difference > 0 then jsonb_build_array(
        jsonb_build_object('account_id', v_gopay_id, 'debit', v_difference),
        jsonb_build_object('account_id', v_other_id, 'credit', v_difference)
      ) else jsonb_build_array(
        jsonb_build_object('account_id', v_other_id, 'debit', -v_difference),
        jsonb_build_object('account_id', v_gopay_id, 'credit', -v_difference)
      ) end,
      'GOPAY_RECONCILIATION',
      p_client_request_id,
      'Rekonsiliasi GoPay',
      p_statement_end,
      p_reason,
      null,
      null
    ) ->> 'journal_id')::uuid;
  end if;

  insert into public.gopay_reconciliations(
    store_id, period_id, statement_start, statement_end, system_balance,
    statement_balance, reason, journal_id, reconciled_by
  ) values (
    v_store_id, v_period_id, p_statement_start, p_statement_end,
    v_system, v_statement, p_reason, v_journal_id, app.current_user_id()
  )
  on conflict (store_id, period_id) do update
    set statement_start = excluded.statement_start,
        statement_end = excluded.statement_end,
        system_balance = excluded.system_balance,
        statement_balance = excluded.statement_balance,
        reason = excluded.reason,
        journal_id = excluded.journal_id,
        reconciled_by = excluded.reconciled_by,
        reconciled_at = now()
  returning id into v_id;

  return jsonb_build_object(
    'status', 'OK',
    'id', v_id,
    'system_balance', v_system,
    'statement_balance', v_statement,
    'difference', v_difference,
    'journal_id', v_journal_id
  );
end;
$$;

grant execute on function public.record_cash_transaction(text, numeric, text, text, text, text, timestamptz, text, text, uuid) to authenticated;
grant execute on function public.record_gopay_topup(numeric, numeric, text, timestamptz, text, uuid) to authenticated;
grant execute on function public.get_account_balance(text, date) to authenticated;
grant execute on function public.record_gopay_reconciliation(date, date, numeric, text, uuid) to authenticated;