-- P11: piutang tersatu, cicilan, aging, dan kartu Lancar/Hutang/Total.

alter table public.receivables add column if not exists client_request_id uuid;
create unique index if not exists receivables_client_request_unique_idx
  on public.receivables(store_id, client_request_id)
  where client_request_id is not null;
alter table public.installments add column if not exists client_request_id uuid;
create unique index if not exists installments_client_request_unique_idx
  on public.installments(store_id, client_request_id)
  where client_request_id is not null;

create or replace function public.record_installment(
  p_receivable_id uuid,
  p_amount numeric,
  p_payment_method text,
  p_account_code text,
  p_paid_at timestamptz,
  p_reference text default null,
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
  v_receivable record;
  v_amount numeric(18,2) := round(coalesce(p_amount, 0), 2);
  v_at timestamptz := coalesce(p_paid_at, now());
  v_method text := upper(trim(coalesce(p_payment_method, '')));
  v_outstanding numeric(18,2);
  v_account_id uuid;
  v_receivable_account_id uuid;
  v_installment_id uuid;
  v_no text;
  v_journal jsonb;
  v_journal_id uuid;
  v_existing record;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if v_amount <= 0 then
    raise exception 'Nominal cicilan harus lebih dari nol.' using errcode = '22023';
  end if;
  if v_method not in ('TUNAI', 'QRIS', 'GOPAY', 'BANK') then
    raise exception 'Metode pembayaran cicilan tidak valid.' using errcode = '22023';
  end if;
  if p_client_request_id is not null then
    select * into v_existing from public.installments
    where store_id = v_store_id and client_request_id = p_client_request_id;
    if v_existing.id is not null then
      return jsonb_build_object(
        'status', 'OK', 'idempotent', true,
        'installment_id', v_existing.id,
        'journal_id', v_existing.journal_id
      );
    end if;
  end if;

  select * into v_receivable from public.receivables
  where store_id = v_store_id and id = p_receivable_id
  for update;
  if v_receivable.id is null or v_receivable.status <> 'OPEN' then
    raise exception 'Piutang terbuka tidak ditemukan.' using errcode = 'P0002';
  end if;
  v_outstanding := v_receivable.principal - v_receivable.paid_amount;
  if v_amount > v_outstanding then
    raise exception 'Cicilan melebihi sisa piutang %.', v_outstanding using errcode = '22023';
  end if;
  perform app.require_open_period(v_store_id, v_at::date);
  v_account_id := app.require_asset_account(v_store_id, p_account_code);
  select id into v_receivable_account_id from public.coa_accounts
  where store_id = v_store_id and code = '1-110' and is_active;

  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text || ':installment', 0));
  v_no := 'CIC-' || to_char(v_at at time zone 'Asia/Jakarta', 'YYYYMMDD') || '-' || lpad((
    select count(*) + 1 from public.installments
    where store_id = v_store_id
      and installment_no like 'CIC-' || to_char(v_at at time zone 'Asia/Jakarta', 'YYYYMMDD') || '-%'
  )::text, 6, '0');
  v_installment_id := gen_random_uuid();
  v_journal := app.post_journal_entry_internal(
    v_store_id,
    v_actor_id,
    jsonb_build_array(
      jsonb_build_object(
        'account_id', v_account_id,
        'debit', v_amount,
        'description', 'Penerimaan cicilan ' || v_receivable.invoice_no
      ),
      jsonb_build_object(
        'account_id', v_receivable_account_id,
        'credit', v_amount,
        'description', 'Pelunasan piutang ' || v_receivable.invoice_no
      )
    ),
    'INSTALLMENT',
    v_installment_id,
    'Cicilan ' || v_no,
    v_at::date,
    p_note,
    null,
    null
  );
  v_journal_id := (v_journal ->> 'journal_id')::uuid;
  insert into public.installments(
    id, receivable_id, store_id, installment_no, amount, payment_method,
    account_code, paid_at, reference, note, journal_id, created_by,
    client_request_id
  ) values (
    v_installment_id,
    v_receivable.id,
    v_store_id,
    v_no,
    v_amount,
    v_method,
    p_account_code,
    v_at,
    nullif(p_reference, ''),
    coalesce(p_note, ''),
    v_journal_id,
    v_actor_id,
    p_client_request_id
  );
  update public.receivables
    set paid_amount = paid_amount + v_amount,
        status = case
          when paid_amount + v_amount >= principal then 'PAID'
          else 'OPEN'
        end,
        updated_at = now()
  where id = v_receivable.id;
  perform app.write_audit(
    v_store_id, v_actor_id, app.current_device_id(),
    'INSTALLMENT_RECEIVED', 'receivable', v_receivable.id, p_note,
    jsonb_build_object('paid_amount', v_receivable.paid_amount),
    jsonb_build_object(
      'installment_id', v_installment_id,
      'amount', v_amount,
      'outstanding', v_outstanding - v_amount
    ),
    '{}'::jsonb
  );
  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'installment_id', v_installment_id,
    'installment_no', v_no,
    'journal_id', v_journal_id,
    'outstanding', v_outstanding - v_amount,
    'receivable_status', case
      when v_outstanding - v_amount <= 0 then 'PAID' else 'OPEN' end
  );
end;
$$;

create or replace function public.update_receivable_terms(
  p_receivable_id uuid,
  p_due_date date,
  p_reminder_days integer,
  p_note text default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_before record;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select * into v_before from public.receivables
  where store_id = v_store_id and id = p_receivable_id
  for update;
  if v_before.id is null then
    raise exception 'Piutang tidak ditemukan.' using errcode = 'P0002';
  end if;
  update public.receivables
    set due_date = p_due_date,
        reminder_days = greatest(coalesce(p_reminder_days, 3), 0),
        note = coalesce(p_note, note),
        updated_at = now()
  where id = v_before.id;
  perform app.write_audit(
    v_store_id, app.current_user_id(), app.current_device_id(),
    'RECEIVABLE_TERMS_UPDATED', 'receivable', v_before.id, p_note,
    jsonb_build_object('due_date', v_before.due_date, 'reminder_days', v_before.reminder_days),
    jsonb_build_object('due_date', p_due_date, 'reminder_days', p_reminder_days),
    '{}'::jsonb
  );
  return jsonb_build_object('status', 'OK', 'receivable_id', v_before.id);
end;
$$;

create or replace function public.create_pemdes_invoice(
  p_invoice_no text,
  p_customer_name text,
  p_principal numeric,
  p_invoice_date date,
  p_due_date date,
  p_description text default null,
  p_client_request_id uuid default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_amount numeric(18,2) := round(coalesce(p_principal, 0), 2);
  v_period_id uuid;
  v_receivable_id uuid;
  v_receivable_account_id uuid;
  v_other_revenue_id uuid;
  v_journal jsonb;
  v_journal_id uuid;
  v_existing record;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if v_amount <= 0 then
    raise exception 'Nilai invoice harus lebih dari nol.' using errcode = '22023';
  end if;
  if nullif(trim(coalesce(p_invoice_no, '')), '') is null
     or nullif(trim(coalesce(p_customer_name, '')), '') is null then
    raise exception 'Nomor invoice dan pelanggan wajib diisi.' using errcode = '22023';
  end if;
  if p_due_date < p_invoice_date then
    raise exception 'Jatuh tempo tidak boleh sebelum tanggal invoice.' using errcode = '22023';
  end if;
  if p_client_request_id is not null then
    select * into v_existing from public.receivables
    where store_id = v_store_id and client_request_id = p_client_request_id;
    if v_existing.id is not null then
      return jsonb_build_object(
        'status', 'OK', 'idempotent', true, 'receivable_id', v_existing.id
      );
    end if;
  end if;
  perform app.require_open_period(v_store_id, p_invoice_date);
  select id into v_receivable_account_id from public.coa_accounts
  where store_id = v_store_id and code = '1-110';
  select id into v_other_revenue_id from public.coa_accounts
  where store_id = v_store_id and code = '4-900';

  v_receivable_id := gen_random_uuid();
  v_journal := app.post_journal_entry_internal(
    v_store_id,
    app.current_user_id(),
    jsonb_build_array(
      jsonb_build_object(
        'account_id', v_receivable_account_id,
        'debit', v_amount,
        'description', 'Piutang ' || p_customer_name
      ),
      jsonb_build_object(
        'account_id', v_other_revenue_id,
        'credit', v_amount,
        'description', coalesce(p_description, 'Invoice ' || p_invoice_no)
      )
    ),
    'PEMDES_INVOICE',
    v_receivable_id,
    'Invoice ' || p_invoice_no,
    p_invoice_date,
    null,
    null,
    null
  );
  v_journal_id := (v_journal ->> 'journal_id')::uuid;
  insert into public.receivables(
    id, store_id, sale_id, source_type, invoice_no, customer_name,
    principal, paid_amount, due_date, note, client_request_id
  ) values (
    v_receivable_id,
    v_store_id,
    null,
    'PEMDES',
    trim(p_invoice_no),
    trim(p_customer_name),
    v_amount,
    0,
    p_due_date,
    coalesce(p_description, ''),
    p_client_request_id
  );
  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'receivable_id', v_receivable_id,
    'journal_id', v_journal_id
  );
end;
$$;

create or replace function public.get_receivables_overview(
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
  v_items jsonb;
  v_totals jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'id', receivable.id,
    'invoice_no', receivable.invoice_no,
    'customer_name', receivable.customer_name,
    'source_type', receivable.source_type,
    'principal', receivable.principal,
    'paid_amount', receivable.paid_amount,
    'outstanding', receivable.principal - receivable.paid_amount,
    'due_date', receivable.due_date,
    'reminder_days', receivable.reminder_days,
    'days_overdue', greatest(p_as_of - receivable.due_date, 0),
    'aging_bucket', case
      when receivable.status = 'PAID' then 'LUNAS'
      when p_as_of <= receivable.due_date then 'LANCAR'
      when p_as_of - receivable.due_date <= 30 then '1-30'
      when p_as_of - receivable.due_date <= 60 then '31-60'
      else '>60'
    end,
    'status', receivable.status
  ) order by receivable.due_date, receivable.invoice_no), '[]'::jsonb)
  into v_items
  from public.receivables receivable
  where receivable.store_id = v_store_id
    and receivable.status <> 'VOID'
    and receivable.created_at::date <= p_as_of;

  select jsonb_build_object(
    'as_of', p_as_of,
    'outstanding', coalesce(sum(principal - paid_amount) filter (where status = 'OPEN'), 0),
    'open_count', count(*) filter (where status = 'OPEN'),
    'customer_count', count(distinct customer_name) filter (where status = 'OPEN'),
    'current', coalesce(sum(principal - paid_amount) filter (
      where status = 'OPEN' and p_as_of <= due_date), 0),
    'days_1_30', coalesce(sum(principal - paid_amount) filter (
      where status = 'OPEN' and p_as_of > due_date and p_as_of - due_date <= 30), 0),
    'days_31_60', coalesce(sum(principal - paid_amount) filter (
      where status = 'OPEN' and p_as_of > due_date and p_as_of - due_date <= 60), 0),
    'days_over_60', coalesce(sum(principal - paid_amount) filter (
      where status = 'OPEN' and p_as_of > due_date and p_as_of - due_date > 60), 0)
  ) into v_totals
  from public.receivables
  where store_id = v_store_id
    and status <> 'VOID'
    and created_at::date <= p_as_of;

  return jsonb_build_object('items', v_items, 'totals', v_totals);
end;
$$;

create or replace function public.get_revenue_cards(
  p_start date,
  p_end date
)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_lancar numeric(18,2) := 0;
  v_hutang numeric(18,2) := 0;
  v_count integer := 0;
  v_customers integer := 0;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_end < p_start then
    raise exception 'Rentang tanggal tidak valid.' using errcode = '22023';
  end if;

  select coalesce(sum(
    case when account.normal_balance = 'DEBIT' then line.debit - line.credit
         else line.credit - line.debit end
  ), 0)
  into v_lancar
  from public.journal_lines line
  join public.journals journal on journal.id = line.journal_id
  join public.coa_accounts account on account.id = line.account_id
  where line.store_id = v_store_id
    and account.code in ('1-100', '1-101', '1-105')
    and journal.source_type in ('SALE', 'SALE_REVERSAL', 'INSTALLMENT')
    and journal.journal_date between p_start and p_end
    and journal.posted_at is not null;

  select
    coalesce(sum(principal - paid_amount), 0),
    count(*),
    count(distinct customer_name)
  into v_hutang, v_count, v_customers
  from public.receivables
  where store_id = v_store_id
    and status = 'OPEN'
    and created_at::date <= p_end;

  return jsonb_build_object(
    'period_start', p_start,
    'period_end', p_end,
    'lancar', v_lancar,
    'hutang', v_hutang,
    'total_tercatat', v_lancar + v_hutang,
    'hutang_count', v_count,
    'customer_count', v_customers
  );
end;
$$;

grant execute on function public.record_installment(uuid, numeric, text, text, timestamptz, text, text, uuid) to authenticated;
grant execute on function public.update_receivable_terms(uuid, date, integer, text) to authenticated;
grant execute on function public.create_pemdes_invoice(text, text, numeric, date, date, text, uuid) to authenticated;
grant execute on function public.get_receivables_overview(date) to authenticated;
grant execute on function public.get_revenue_cards(date, date) to authenticated;