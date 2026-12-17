-- P12: delapan laporan wajib, buku jurnal/besar, dan metadata arsip Drive.

create or replace function public.get_trial_balance(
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
  v_rows jsonb;
  v_totals jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_end < p_start then
    raise exception 'Rentang laporan tidak valid.' using errcode = '22023';
  end if;

  with balances as (
    select
      account.id,
      account.code,
      account.name,
      account.account_type,
      account.normal_balance,
      coalesce(sum(line.debit) filter (where journal.journal_date < p_start), 0) as opening_debit,
      coalesce(sum(line.credit) filter (where journal.journal_date < p_start), 0) as opening_credit,
      coalesce(sum(line.debit) filter (where journal.journal_date between p_start and p_end), 0) as period_debit,
      coalesce(sum(line.credit) filter (where journal.journal_date between p_start and p_end), 0) as period_credit,
      coalesce(sum(line.debit) filter (where journal.journal_date <= p_end), 0) as closing_debit_raw,
      coalesce(sum(line.credit) filter (where journal.journal_date <= p_end), 0) as closing_credit_raw
    from public.coa_accounts account
    left join public.journal_lines line
      on line.account_id = account.id and line.store_id = account.store_id
    left join public.journals journal
      on journal.id = line.journal_id and journal.posted_at is not null
    where account.store_id = v_store_id
      and account.is_active and account.deleted_at is null
    group by account.id, account.code, account.name, account.account_type, account.normal_balance
  ), presented as (
    select
      *,
      case when normal_balance = 'DEBIT' then opening_debit - opening_credit
           else opening_credit - opening_debit end as opening_balance,
      case when normal_balance = 'DEBIT' then closing_debit_raw - closing_credit_raw
           else closing_credit_raw - closing_debit_raw end as closing_balance
    from balances
  )
  select
    coalesce(jsonb_agg(jsonb_build_object(
      'account_id', id,
      'code', code,
      'name', name,
      'account_type', account_type,
      'normal_balance', normal_balance,
      'opening_balance', opening_balance,
      'debit', period_debit,
      'credit', period_credit,
      'closing_balance', closing_balance,
      'closing_debit', case when closing_balance >= 0 and normal_balance = 'DEBIT' then closing_balance
                            when closing_balance < 0 and normal_balance = 'CREDIT' then -closing_balance
                            else 0 end,
      'closing_credit', case when closing_balance >= 0 and normal_balance = 'CREDIT' then closing_balance
                             when closing_balance < 0 and normal_balance = 'DEBIT' then -closing_balance
                             else 0 end
    ) order by code), '[]'::jsonb)
  into v_rows
  from presented;

  select jsonb_build_object(
    'opening_debit', coalesce(sum((row_data ->> 'opening_balance')::numeric) filter (
      where row_data ->> 'normal_balance' = 'DEBIT'), 0),
    'opening_credit', coalesce(sum((row_data ->> 'opening_balance')::numeric) filter (
      where row_data ->> 'normal_balance' = 'CREDIT'), 0),
    'period_debit', coalesce(sum((row_data ->> 'debit')::numeric), 0),
    'period_credit', coalesce(sum((row_data ->> 'credit')::numeric), 0),
    'closing_debit', coalesce(sum((row_data ->> 'closing_debit')::numeric), 0),
    'closing_credit', coalesce(sum((row_data ->> 'closing_credit')::numeric), 0),
    'balanced', coalesce(sum((row_data ->> 'closing_debit')::numeric), 0)
      = coalesce(sum((row_data ->> 'closing_credit')::numeric), 0)
  )
  into v_totals
  from jsonb_array_elements(v_rows) row_data;

  return jsonb_build_object(
    'report_type', 'TRIAL_BALANCE',
    'period_start', p_start,
    'period_end', p_end,
    'rows', v_rows,
    'totals', v_totals
  );
end;
$$;

create or replace function public.get_balance_sheet(p_as_of date)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_assets jsonb;
  v_liabilities jsonb;
  v_equity jsonb;
  v_total_assets numeric(18,2);
  v_total_liabilities numeric(18,2);
  v_total_equity numeric(18,2);
  v_current_earnings numeric(18,2);
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;

  with balances as (
    select
      account.code,
      account.name,
      account.account_type,
      account.normal_balance,
      case when account.account_type = 'ASSET'
        then coalesce(sum(line.debit - line.credit), 0)
        else coalesce(sum(line.credit - line.debit), 0) end as balance
    from public.coa_accounts account
    left join public.journal_lines line
      on line.account_id = account.id and line.store_id = account.store_id
    left join public.journals journal
      on journal.id = line.journal_id
      and journal.posted_at is not null
      and journal.journal_date <= p_as_of
    where account.store_id = v_store_id and account.is_active
    group by account.id, account.code, account.name, account.account_type, account.normal_balance
  )
  select
    coalesce(jsonb_agg(jsonb_build_object('code', code, 'name', name, 'normal_balance', normal_balance, 'amount', balance)
      order by code) filter (where account_type = 'ASSET'), '[]'::jsonb),
    coalesce(jsonb_agg(jsonb_build_object('code', code, 'name', name, 'normal_balance', normal_balance, 'amount', balance)
      order by code) filter (where account_type = 'LIABILITY'), '[]'::jsonb),
    coalesce(jsonb_agg(jsonb_build_object('code', code, 'name', name, 'normal_balance', normal_balance, 'amount', balance)
      order by code) filter (where account_type = 'EQUITY'), '[]'::jsonb),
    coalesce(sum(balance) filter (where account_type = 'ASSET'), 0),
    coalesce(sum(balance) filter (where account_type = 'LIABILITY'), 0),
    coalesce(sum(balance) filter (where account_type = 'EQUITY'), 0),
    coalesce(sum(balance) filter (where account_type = 'REVENUE'), 0)
      + coalesce(sum(balance) filter (where account_type = 'EXPENSE'), 0)
  into v_assets, v_liabilities, v_equity, v_total_assets, v_total_liabilities,
       v_total_equity, v_current_earnings
  from balances;

  return jsonb_build_object(
    'report_type', 'BALANCE_SHEET',
    'as_of', p_as_of,
    'assets', v_assets,
    'liabilities', v_liabilities,
    'equity', v_equity,
    'current_earnings', v_current_earnings,
    'total_assets', v_total_assets,
    'total_liabilities', v_total_liabilities,
    'total_equity', v_total_equity + v_current_earnings,
    'total_liabilities_equity', v_total_liabilities + v_total_equity + v_current_earnings,
    'balanced', v_total_assets = v_total_liabilities + v_total_equity + v_current_earnings
  );
end;
$$;

create or replace function public.get_income_statement(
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
  v_revenue jsonb;
  v_expense jsonb;
  v_total_revenue numeric(18,2);
  v_total_expense numeric(18,2);
  v_omzet numeric(18,2);
  v_tax numeric(18,2);
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  with movements as (
    select
      account.code,
      account.name,
      account.account_type,
      case when account.account_type = 'REVENUE'
        then coalesce(sum(line.credit - line.debit), 0)
        else coalesce(sum(line.debit - line.credit), 0) end as amount
    from public.coa_accounts account
    left join public.journal_lines line
      on line.account_id = account.id and line.store_id = account.store_id
    left join public.journals journal
      on journal.id = line.journal_id
      and journal.posted_at is not null
      and journal.journal_date between p_start and p_end
    where account.store_id = v_store_id
      and account.account_type in ('REVENUE', 'EXPENSE')
      and account.is_active
    group by account.id, account.code, account.name, account.account_type
  )
  select
    coalesce(jsonb_agg(jsonb_build_object('code', code, 'name', name, 'amount', amount)
      order by code) filter (where account_type = 'REVENUE'), '[]'::jsonb),
    coalesce(jsonb_agg(jsonb_build_object('code', code, 'name', name, 'amount', amount)
      order by code) filter (where account_type = 'EXPENSE'), '[]'::jsonb),
    coalesce(sum(amount) filter (where account_type = 'REVENUE'), 0),
    coalesce(sum(amount) filter (where account_type = 'EXPENSE'), 0),
    coalesce(sum(amount) filter (
      where account_type = 'REVENUE'
        and (code like '4-1%' or code like '4-2%')
    ), 0),
    coalesce(sum(amount) filter (where code = '5-601'), 0)
  into v_revenue, v_expense, v_total_revenue, v_total_expense, v_omzet, v_tax
  from movements;

  return jsonb_build_object(
    'report_type', 'INCOME_STATEMENT',
    'period_start', p_start,
    'period_end', p_end,
    'revenue', v_revenue,
    'expense', v_expense,
    'omzet', v_omzet,
    'total_revenue', v_total_revenue,
    'total_expense', v_total_expense,
    'tax', v_tax,
    'net_income', v_total_revenue - v_total_expense,
    'net_income_after_tax', v_total_revenue - v_total_expense
  );
end;
$$;

create or replace function public.get_cash_flow(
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
  v_rows jsonb;
  v_opening numeric(18,2);
  v_net numeric(18,2);
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;

  with flows as (
    select
      case
        when journal.source_type in ('CASH_CAPITAL_IN', 'CASH_CAPITAL_OUT', 'CAPITAL_IN', 'CAPITAL_OUT')
          then 'PENDANAAN'
        when journal.source_type in ('ASSET_PURCHASE', 'ASSET_DISPOSAL')
          then 'INVESTASI'
        else 'OPERASI'
      end as category,
      case when account.normal_balance = 'DEBIT' then line.debit - line.credit
           else line.credit - line.debit end as movement
    from public.journal_lines line
    join public.journals journal on journal.id = line.journal_id
    join public.coa_accounts account on account.id = line.account_id
    where line.store_id = v_store_id
      and account.code in ('1-100', '1-101', '1-105')
      and journal.journal_date between p_start and p_end
      and journal.posted_at is not null
  )
  select coalesce(jsonb_agg(jsonb_build_object(
    'category', category,
    'net_cash_flow', net_cash_flow
  ) order by category), '[]'::jsonb), coalesce(sum(net_cash_flow), 0)
  into v_rows, v_net
  from (
    select category, sum(movement) as net_cash_flow
    from flows
    group by category
  ) grouped;

  select coalesce(sum(
    case when account.normal_balance = 'DEBIT' then line.debit - line.credit
         else line.credit - line.debit end
  ), 0)
  into v_opening
  from public.journal_lines line
  join public.journals journal on journal.id = line.journal_id
  join public.coa_accounts account on account.id = line.account_id
  where line.store_id = v_store_id
    and account.code in ('1-100', '1-101', '1-105')
    and journal.journal_date < p_start
    and journal.posted_at is not null;

  return jsonb_build_object(
    'report_type', 'CASH_FLOW',
    'period_start', p_start,
    'period_end', p_end,
    'opening_cash', v_opening,
    'categories', v_rows,
    'net_cash_flow', v_net,
    'closing_cash', v_opening + v_net
  );
end;
$$;

create or replace function public.get_equity_changes(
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
  v_rows jsonb;
  v_net_income numeric(18,2);
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  with equity as (
    select
      account.code,
      account.name,
      account.normal_balance,
      case when account.normal_balance = 'DEBIT'
        then coalesce(sum(line.debit - line.credit), 0)
        else coalesce(sum(line.credit - line.debit), 0) end as movement
    from public.coa_accounts account
    left join public.journal_lines line
      on line.account_id = account.id and line.store_id = account.store_id
    left join public.journals journal
      on journal.id = line.journal_id
      and journal.posted_at is not null
      and journal.journal_date between p_start and p_end
    where account.store_id = v_store_id and account.account_type = 'EQUITY'
    group by account.id, account.code, account.name, account.normal_balance
  )
  select coalesce(jsonb_agg(jsonb_build_object(
    'code', code, 'name', name, 'movement', movement
  ) order by code), '[]'::jsonb)
  into v_rows from equity;
  v_net_income := (public.get_income_statement(p_start, p_end) ->> 'net_income')::numeric;
  return jsonb_build_object(
    'report_type', 'EQUITY_CHANGES',
    'period_start', p_start,
    'period_end', p_end,
    'rows', v_rows,
    'net_income', v_net_income
  );
end;
$$;

create or replace function public.get_journal_book(
  p_start date,
  p_end date,
  p_account_code text default null
)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_rows jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'journal_id', journal.id,
    'journal_no', journal.journal_no,
    'journal_date', journal.journal_date,
    'source_type', journal.source_type,
    'description', journal.description,
    'account_code', account.code,
    'account_name', account.name,
    'line_description', line.description,
    'debit', line.debit,
    'credit', line.credit
  ) order by journal.journal_date, journal.journal_no, line.line_no), '[]'::jsonb)
  into v_rows
  from public.journal_lines line
  join public.journals journal on journal.id = line.journal_id
  join public.coa_accounts account on account.id = line.account_id
  where line.store_id = v_store_id
    and journal.journal_date between p_start and p_end
    and journal.posted_at is not null
    and (p_account_code is null or account.code = p_account_code);
  return jsonb_build_object(
    'report_type', case when p_account_code is null then 'JOURNAL' else 'LEDGER' end,
    'period_start', p_start,
    'period_end', p_end,
    'account_code', p_account_code,
    'rows', v_rows
  );
end;
$$;

create or replace function public.get_monthly_recap(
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
  v_rows jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'date', sales_day,
    'transaction_count', transaction_count,
    'subtotal', subtotal,
    'discount', discount,
    'total', total,
    'hpp', hpp,
    'gross_margin', total - hpp
  ) order by sales_day), '[]'::jsonb)
  into v_rows
  from (
    select
      (sale.sold_at at time zone 'Asia/Jakarta')::date as sales_day,
      count(*) as transaction_count,
      sum(sale.subtotal) as subtotal,
      sum(sale.discount_total) as discount,
      sum(sale.total) as total,
      coalesce(sum(item.hpp), 0) as hpp
    from public.sales sale
    left join lateral (
      select sum(sale_item.quantity * sale_item.hpp_snapshot) as hpp
      from public.sale_items sale_item
      where sale_item.sale_id = sale.id
    ) item on true
    where sale.store_id = v_store_id
      and sale.status = 'POSTED'
      and (sale.sold_at at time zone 'Asia/Jakarta')::date between p_start and p_end
    group by sales_day
  ) recap;
  return jsonb_build_object(
    'report_type', 'MONTHLY_RECAP',
    'period_start', p_start,
    'period_end', p_end,
    'rows', v_rows
  );
end;
$$;

create or replace function public.get_coa_report()
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_rows jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'code', code,
    'name', name,
    'account_type', account_type,
    'normal_balance', normal_balance,
    'is_system', is_system,
    'is_active', is_active
  ) order by code), '[]'::jsonb)
  into v_rows
  from public.coa_accounts
  where store_id = v_store_id and deleted_at is null;
  return jsonb_build_object('report_type', 'COA', 'rows', v_rows);
end;
$$;

create or replace function public.get_catalog_report()
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_rows jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'code', product.code,
    'name', product.name,
    'category', product.category,
    'unit', product.base_unit,
    'hpp', product.moving_average_cost,
    'price', product.sale_price,
    'stock', app.current_stock(v_store_id, product.id),
    'minimum_stock', product.minimum_stock,
    'barcode', product.barcode,
    'product_kind', product.product_kind
  ) order by product.code), '[]'::jsonb)
  into v_rows
  from public.products product
  where product.store_id = v_store_id and product.deleted_at is null;
  return jsonb_build_object('report_type', 'CATALOG', 'rows', v_rows);
end;
$$;

create or replace function public.register_drive_file(
  p_drive_file_id text,
  p_fiscal_year integer,
  p_category text,
  p_file_name text,
  p_mime_type text,
  p_size_bytes bigint,
  p_checksum text,
  p_is_permanent boolean default false,
  p_metadata jsonb default '{}'::jsonb,
  p_verified boolean default false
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
  if p_category not in ('LAPORAN', 'INVOICE', 'LOGO', 'ASET', 'ARSIP', 'BUKTI', 'LAINNYA') then
    raise exception 'Kategori Drive tidak valid.' using errcode = '22023';
  end if;
  insert into public.drive_files(
    store_id, drive_file_id, fiscal_year, category, file_name, mime_type,
    size_bytes, checksum, is_permanent, verified_at, metadata
  ) values (
    v_store_id,
    p_drive_file_id,
    p_fiscal_year,
    p_category,
    p_file_name,
    p_mime_type,
    p_size_bytes,
    p_checksum,
    coalesce(p_is_permanent, false),
    case when p_verified then now() else null end,
    coalesce(p_metadata, '{}'::jsonb)
  )
  on conflict (store_id, drive_file_id) do update
    set file_name = excluded.file_name,
        mime_type = excluded.mime_type,
        size_bytes = excluded.size_bytes,
        checksum = excluded.checksum,
        is_permanent = excluded.is_permanent,
        verified_at = case when p_verified then now() else public.drive_files.verified_at end,
        metadata = excluded.metadata,
        permanently_deleted_at = null
  returning id into v_id;
  return jsonb_build_object('status', 'OK', 'id', v_id);
end;
$$;

grant execute on function public.get_trial_balance(date, date) to authenticated;
grant execute on function public.get_balance_sheet(date) to authenticated;
grant execute on function public.get_income_statement(date, date) to authenticated;
grant execute on function public.get_cash_flow(date, date) to authenticated;
grant execute on function public.get_equity_changes(date, date) to authenticated;
grant execute on function public.get_journal_book(date, date, text) to authenticated;
grant execute on function public.get_monthly_recap(date, date) to authenticated;
grant execute on function public.get_coa_report() to authenticated;
grant execute on function public.get_catalog_report() to authenticated;
grant execute on function public.register_drive_file(text, integer, text, text, text, bigint, text, boolean, jsonb, boolean) to authenticated;