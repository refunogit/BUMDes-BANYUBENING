-- P14: pajak 0,5%, bagi hasil tier, pembayaran, dan rekap tahunan.

create or replace function app.business_omzet(p_store_id uuid, p_start date, p_end date)
returns numeric(18,2)
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select coalesce(sum(line.credit - line.debit), 0)::numeric(18,2)
  from public.journal_lines line
  join public.journals journal on journal.id = line.journal_id
  join public.coa_accounts account on account.id = line.account_id
  where line.store_id = p_store_id
    and account.account_type = 'REVENUE'
    and (account.code like '4-1%' or account.code like '4-2%')
    and journal.journal_date between p_start and p_end
    and journal.posted_at is not null;
$$;
revoke all on function app.business_omzet(uuid, date, date) from public, anon, authenticated;

create or replace function app.pades_rate_for(p_store_id uuid, p_omzet numeric)
returns numeric
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_threshold numeric(18,2);
  v_tier1 numeric(9,6);
  v_tier2 numeric(9,6);
begin
  select pades_threshold, pades_tier_1_rate, pades_tier_2_rate
  into v_threshold, v_tier1, v_tier2
  from public.stores where id = p_store_id;
  if p_omzet <= 0 then
    return 0;
  elsif p_omzet < v_threshold then
    return v_tier1;
  end if;
  return v_tier2;
end;
$$;
revoke all on function app.pades_rate_for(uuid, numeric) from public, anon, authenticated;

create or replace function public.calculate_monthly_tax(
  p_year integer,
  p_month integer
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_period_id uuid;
  v_period record;
  v_start date;
  v_end date;
  v_omzet numeric(18,2);
  v_rate numeric(9,6);
  v_tax numeric(18,2);
  v_existing record;
  v_tax_expense_id uuid;
  v_tax_payable_id uuid;
  v_delta numeric(18,2);
  v_journal jsonb;
  v_journal_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_month < 1 or p_month > 12 then
    raise exception 'Bulan pajak tidak valid.' using errcode = '22023';
  end if;
  v_start := make_date(p_year, p_month, 1);
  v_end := (v_start + interval '1 month - 1 day')::date;
  v_period_id := app.ensure_month_period(v_store_id, v_start);
  select * into v_period from public.periods where id = v_period_id;
  if v_period.status = 'CLOSED' then
    raise exception 'Periode pajak sudah dikunci.' using errcode = '23514';
  end if;
  select tax_rate into v_rate from public.stores where id = v_store_id;
  v_omzet := app.business_omzet(v_store_id, v_start, v_end);
  v_tax := round(v_omzet * v_rate, 0);

  select * into v_existing from public.tax_months
  where store_id = v_store_id and period_id = v_period_id
  for update;
  if v_existing.id is not null and v_existing.status = 'PAID' then
    return jsonb_build_object(
      'status', 'PAID_LOCKED',
      'tax_month_id', v_existing.id,
      'omzet', v_existing.omzet,
      'tax_amount', v_existing.tax_amount
    );
  end if;
  if v_existing.id is not null
     and v_existing.omzet = v_omzet
     and v_existing.tax_amount = v_tax then
    return jsonb_build_object(
      'status', 'OK',
      'idempotent', true,
      'tax_month_id', v_existing.id,
      'omzet', v_omzet,
      'tax_rate', v_rate,
      'tax_amount', v_tax,
      'accrual_journal_id', v_existing.accrual_journal_id
    );
  end if;

  select id into v_tax_expense_id from public.coa_accounts
  where store_id = v_store_id and code = '5-601';
  select id into v_tax_payable_id from public.coa_accounts
  where store_id = v_store_id and code = '2-202';
  if v_tax_expense_id is null or v_tax_payable_id is null then
    raise exception 'Akun pajak 5-601/2-202 belum tersedia.' using errcode = '23503';
  end if;

  if v_existing.id is null then
    insert into public.tax_months(
      store_id, period_id, omzet, tax_rate, tax_amount, status
    ) values (
      v_store_id, v_period_id, v_omzet, v_rate, v_tax,
      case when v_tax = 0 then 'PAID' else 'ACCRUED' end
    )
    returning id into v_existing.id;
    v_delta := v_tax;
  else
    v_delta := v_tax - v_existing.tax_amount;
    update public.tax_months
      set omzet = v_omzet,
          tax_rate = v_rate,
          tax_amount = v_tax,
          updated_at = now()
    where id = v_existing.id;
  end if;

  if v_delta <> 0 then
    v_journal := app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      case when v_delta > 0 then jsonb_build_array(
        jsonb_build_object('account_id', v_tax_expense_id, 'debit', v_delta),
        jsonb_build_object('account_id', v_tax_payable_id, 'credit', v_delta)
      ) else jsonb_build_array(
        jsonb_build_object('account_id', v_tax_payable_id, 'debit', -v_delta),
        jsonb_build_object('account_id', v_tax_expense_id, 'credit', -v_delta)
      ) end,
      case when v_existing.accrual_journal_id is null then 'TAX_ACCRUAL' else 'TAX_ADJUSTMENT' end,
      gen_random_uuid(),
      'Pajak bulanan ' || to_char(v_start, 'MM-YYYY'),
      v_end,
      null,
      null,
      null
    );
    v_journal_id := (v_journal ->> 'journal_id')::uuid;
    update public.tax_months
      set accrual_journal_id = coalesce(accrual_journal_id, v_journal_id)
    where id = v_existing.id;
  end if;

  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'tax_month_id', v_existing.id,
    'period_id', v_period_id,
    'omzet', v_omzet,
    'tax_rate', v_rate,
    'tax_amount', v_tax,
    'accrual_journal_id', coalesce(v_journal_id, v_existing.accrual_journal_id)
  );
end;
$$;

create or replace function public.pay_monthly_tax(
  p_year integer,
  p_month integer,
  p_amount numeric,
  p_account_code text,
  p_paid_at timestamptz,
  p_reported_at date,
  p_bpe_ntpn text,
  p_evidence_drive_file_id uuid default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_period_id uuid;
  v_tax record;
  v_amount numeric(18,2) := round(coalesce(p_amount, 0), 2);
  v_asset_id uuid;
  v_payable_id uuid;
  v_journal jsonb;
  v_journal_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  v_period_id := app.ensure_month_period(v_store_id, make_date(p_year, p_month, 1));
  select * into v_tax from public.tax_months
  where store_id = v_store_id and period_id = v_period_id
  for update;
  if v_tax.id is null then
    raise exception 'Pajak bulan ini belum dihitung.' using errcode = 'P0002';
  end if;
  if v_tax.status = 'PAID' then
    return jsonb_build_object('status', 'ALREADY_PAID', 'tax_month_id', v_tax.id);
  end if;
  if v_amount <> v_tax.tax_amount then
    raise exception 'Pembayaran pajak harus sebesar %.', v_tax.tax_amount using errcode = '22023';
  end if;
  if v_amount > 0 then
    if p_account_code not in ('1-100', '1-105') then
      raise exception 'Pembayaran pajak dari Kas atau Bank.' using errcode = '22023';
    end if;
    v_asset_id := app.require_asset_account(v_store_id, p_account_code);
    select id into v_payable_id from public.coa_accounts
    where store_id = v_store_id and code = '2-202';
    v_journal := app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      jsonb_build_array(
        jsonb_build_object('account_id', v_payable_id, 'debit', v_amount),
        jsonb_build_object('account_id', v_asset_id, 'credit', v_amount)
      ),
      'TAX_PAYMENT',
      v_tax.id,
      'Bayar pajak ' || to_char(make_date(p_year, p_month, 1), 'MM-YYYY'),
      coalesce(p_paid_at::date, current_date),
      null,
      null,
      null
    );
    v_journal_id := (v_journal ->> 'journal_id')::uuid;
  end if;
  update public.tax_months
    set status = 'PAID',
        payment_journal_id = v_journal_id,
        paid_at = coalesce(p_paid_at, now()),
        reported_at = p_reported_at,
        bpe_ntpn = nullif(trim(coalesce(p_bpe_ntpn, '')), ''),
        evidence_drive_file_id = p_evidence_drive_file_id,
        updated_at = now()
  where id = v_tax.id;
  return jsonb_build_object(
    'status', 'OK',
    'tax_month_id', v_tax.id,
    'payment_journal_id', v_journal_id
  );
end;
$$;

create or replace function public.calculate_pades(
  p_year integer,
  p_month integer,
  p_manual_rate numeric default null,
  p_approval_password text default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_period_id uuid;
  v_period record;
  v_start date;
  v_end date;
  v_omzet numeric(18,2);
  v_rate numeric(9,6);
  v_amount numeric(18,2);
  v_existing record;
  v_expense_id uuid;
  v_payable_id uuid;
  v_delta numeric(18,2);
  v_journal jsonb;
  v_journal_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_month < 1 or p_month > 12 then
    raise exception 'Bulan bagi hasil tidak valid.' using errcode = '22023';
  end if;
  if p_manual_rate is not null then
    perform app.require_approval(v_store_id, p_approval_password, 'override tarif bagi hasil');
    if p_manual_rate < 0 or p_manual_rate > 1 then
      raise exception 'Tarif bagi hasil harus antara 0 dan 1.' using errcode = '22023';
    end if;
  end if;
  v_start := make_date(p_year, p_month, 1);
  v_end := (v_start + interval '1 month - 1 day')::date;
  v_period_id := app.ensure_month_period(v_store_id, v_start);
  select * into v_period from public.periods where id = v_period_id;
  if v_period.status = 'CLOSED' then
    raise exception 'Periode bagi hasil sudah dikunci.' using errcode = '23514';
  end if;
  v_omzet := app.business_omzet(v_store_id, v_start, v_end);
  v_rate := coalesce(p_manual_rate, app.pades_rate_for(v_store_id, v_omzet));
  v_amount := round(v_omzet * v_rate, 0);

  select * into v_existing from public.pades_months
  where store_id = v_store_id and period_id = v_period_id
  for update;
  if v_existing.id is not null and v_existing.status = 'PAID' then
    return jsonb_build_object(
      'status', 'PAID_LOCKED',
      'pades_month_id', v_existing.id,
      'omzet', v_existing.omzet,
      'amount', v_existing.amount
    );
  end if;
  if v_existing.id is not null
     and v_existing.omzet = v_omzet
     and v_existing.tier_rate = v_rate
     and v_existing.amount = v_amount then
    return jsonb_build_object(
      'status', 'OK',
      'idempotent', true,
      'pades_month_id', v_existing.id,
      'omzet', v_omzet,
      'tier_rate', v_rate,
      'amount', v_amount,
      'accrual_journal_id', v_existing.accrual_journal_id
    );
  end if;

  select id into v_expense_id from public.coa_accounts
  where store_id = v_store_id and code = '5-701';
  select id into v_payable_id from public.coa_accounts
  where store_id = v_store_id and code = '2-201';
  if v_existing.id is null then
    insert into public.pades_months(
      store_id, period_id, omzet, tier_rate, amount, status, approved_by, approved_at
    ) values (
      v_store_id, v_period_id, v_omzet, v_rate, v_amount,
      case when v_amount = 0 then 'PAID' else 'ACCRUED' end,
      case when p_manual_rate is not null then app.current_user_id() else null end,
      case when p_manual_rate is not null then now() else null end
    )
    returning id into v_existing.id;
    v_delta := v_amount;
  else
    v_delta := v_amount - v_existing.amount;
    update public.pades_months
      set omzet = v_omzet,
          tier_rate = v_rate,
          amount = v_amount,
          approved_by = case when p_manual_rate is not null then app.current_user_id() else approved_by end,
          approved_at = case when p_manual_rate is not null then now() else approved_at end,
          updated_at = now()
    where id = v_existing.id;
  end if;

  if v_delta <> 0 then
    v_journal := app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      case when v_delta > 0 then jsonb_build_array(
        jsonb_build_object('account_id', v_expense_id, 'debit', v_delta),
        jsonb_build_object('account_id', v_payable_id, 'credit', v_delta)
      ) else jsonb_build_array(
        jsonb_build_object('account_id', v_payable_id, 'debit', -v_delta),
        jsonb_build_object('account_id', v_expense_id, 'credit', -v_delta)
      ) end,
      case when v_existing.accrual_journal_id is null then 'PADES_ACCRUAL' else 'PADES_ADJUSTMENT' end,
      gen_random_uuid(),
      'Bagi hasil ' || to_char(v_start, 'MM-YYYY'),
      v_end,
      case when p_manual_rate is not null then 'Override tarif manual' else null end,
      null,
      null
    );
    v_journal_id := (v_journal ->> 'journal_id')::uuid;
    update public.pades_months
      set accrual_journal_id = coalesce(accrual_journal_id, v_journal_id)
    where id = v_existing.id;
  end if;

  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'pades_month_id', v_existing.id,
    'period_id', v_period_id,
    'omzet', v_omzet,
    'tier_rate', v_rate,
    'amount', v_amount,
    'accrual_journal_id', coalesce(v_journal_id, v_existing.accrual_journal_id)
  );
end;
$$;

create or replace function public.pay_pades(
  p_year integer,
  p_month integer,
  p_amount numeric,
  p_account_code text,
  p_paid_at timestamptz,
  p_note text default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_period_id uuid;
  v_pades record;
  v_amount numeric(18,2) := round(coalesce(p_amount, 0), 2);
  v_asset_id uuid;
  v_payable_id uuid;
  v_journal jsonb;
  v_journal_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  v_period_id := app.ensure_month_period(v_store_id, make_date(p_year, p_month, 1));
  select * into v_pades from public.pades_months
  where store_id = v_store_id and period_id = v_period_id
  for update;
  if v_pades.id is null then
    raise exception 'Bagi hasil bulan ini belum dihitung.' using errcode = 'P0002';
  end if;
  if v_pades.status = 'PAID' then
    return jsonb_build_object('status', 'ALREADY_PAID', 'pades_month_id', v_pades.id);
  end if;
  if v_amount <> v_pades.amount then
    raise exception 'Pembayaran bagi hasil harus sebesar %.', v_pades.amount using errcode = '22023';
  end if;
  if v_amount > 0 then
    if p_account_code not in ('1-100', '1-105') then
      raise exception 'Pembayaran bagi hasil dari Kas atau Bank.' using errcode = '22023';
    end if;
    v_asset_id := app.require_asset_account(v_store_id, p_account_code);
    select id into v_payable_id from public.coa_accounts
    where store_id = v_store_id and code = '2-201';
    v_journal := app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      jsonb_build_array(
        jsonb_build_object('account_id', v_payable_id, 'debit', v_amount),
        jsonb_build_object('account_id', v_asset_id, 'credit', v_amount)
      ),
      'PADES_PAYMENT',
      v_pades.id,
      'Bayar bagi hasil ' || to_char(make_date(p_year, p_month, 1), 'MM-YYYY'),
      coalesce(p_paid_at::date, current_date),
      p_note,
      null,
      null
    );
    v_journal_id := (v_journal ->> 'journal_id')::uuid;
  end if;
  update public.pades_months
    set status = 'PAID',
        payment_journal_id = v_journal_id,
        paid_at = coalesce(p_paid_at, now()),
        note = coalesce(p_note, note),
        updated_at = now()
  where id = v_pades.id;
  return jsonb_build_object(
    'status', 'OK',
    'pades_month_id', v_pades.id,
    'payment_journal_id', v_journal_id
  );
end;
$$;

create or replace function public.get_tax_pades_recap(p_year integer)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_rows jsonb;
  v_totals jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  with months as (
    select generate_series(1, 12) as month
  ), tax as (
    select period.month, tax.omzet, tax.tax_rate, tax.tax_amount, tax.status,
           tax.paid_at, tax.reported_at, tax.bpe_ntpn
    from public.tax_months tax
    join public.periods period on period.id = tax.period_id
    where tax.store_id = v_store_id and period.year = p_year
  ), pades as (
    select period.month, pades.omzet, pades.tier_rate, pades.amount, pades.status,
           pades.paid_at
    from public.pades_months pades
    join public.periods period on period.id = pades.period_id
    where pades.store_id = v_store_id and period.year = p_year
  )
  select coalesce(jsonb_agg(jsonb_build_object(
    'month', months.month,
    'omzet_tax', coalesce(tax.omzet, 0),
    'tax_rate', coalesce(tax.tax_rate, 0),
    'tax_amount', coalesce(tax.tax_amount, 0),
    'tax_status', coalesce(tax.status, 'BELUM'),
    'tax_paid_at', tax.paid_at,
    'reported_at', tax.reported_at,
    'bpe_ntpn', tax.bpe_ntpn,
    'omzet_pades', coalesce(pades.omzet, 0),
    'pades_rate', coalesce(pades.tier_rate, 0),
    'pades_amount', coalesce(pades.amount, 0),
    'pades_status', coalesce(pades.status, 'BELUM'),
    'pades_paid_at', pades.paid_at
  ) order by months.month), '[]'::jsonb)
  into v_rows
  from months
  left join tax on tax.month = months.month
  left join pades on pades.month = months.month;

  select jsonb_build_object(
    'omzet_tax', coalesce(sum((row_data ->> 'omzet_tax')::numeric), 0),
    'tax_amount', coalesce(sum((row_data ->> 'tax_amount')::numeric), 0),
    'omzet_pades', coalesce(sum((row_data ->> 'omzet_pades')::numeric), 0),
    'pades_amount', coalesce(sum((row_data ->> 'pades_amount')::numeric), 0)
  ) into v_totals
  from jsonb_array_elements(v_rows) row_data;
  return jsonb_build_object(
    'year', p_year,
    'rows', v_rows,
    'totals', v_totals
  );
end;
$$;

grant execute on function public.calculate_monthly_tax(integer, integer) to authenticated;
grant execute on function public.pay_monthly_tax(integer, integer, numeric, text, timestamptz, date, text, uuid) to authenticated;
grant execute on function public.calculate_pades(integer, integer, numeric, text) to authenticated;
grant execute on function public.pay_pades(integer, integer, numeric, text, timestamptz, text) to authenticated;
grant execute on function public.get_tax_pades_recap(integer) to authenticated;