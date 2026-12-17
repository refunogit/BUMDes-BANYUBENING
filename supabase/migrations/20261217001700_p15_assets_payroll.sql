-- P15/M9-M10: aset garis lurus bulan penuh, pelepasan, payroll unik, dan slip.

create or replace function public.add_asset(
  p_asset_code text,
  p_name text,
  p_category text,
  p_is_land boolean,
  p_acquisition_date date,
  p_in_service_date date,
  p_cost numeric,
  p_useful_life_months integer default null,
  p_asset_account_code text default '1-220',
  p_funding_account_code text default '1-100',
  p_salvage_value numeric default 0,
  p_record_acquisition boolean default true
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_asset_id uuid;
  v_cost numeric(18,2) := round(coalesce(p_cost, 0), 2);
  v_salvage numeric(18,2) := round(coalesce(p_salvage_value, 0), 2);
  v_asset_account_id uuid;
  v_funding_account_id uuid;
  v_journal jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if nullif(trim(coalesce(p_asset_code, '')), '') is null
     or nullif(trim(coalesce(p_name, '')), '') is null then
    raise exception 'Kode dan nama aset wajib diisi.' using errcode = '22023';
  end if;
  if v_cost < 0 or v_salvage < 0 or v_salvage > v_cost then
    raise exception 'Nilai aset/residu tidak valid.' using errcode = '22023';
  end if;
  if p_is_land and p_useful_life_months is not null then
    raise exception 'Tanah tidak memiliki masa manfaat/penyusutan.' using errcode = '22023';
  end if;
  if not p_is_land and coalesce(p_useful_life_months, 0) <= 0 then
    raise exception 'Aset selain tanah wajib memiliki masa manfaat.' using errcode = '22023';
  end if;
  if p_asset_account_code not in ('1-210', '1-220') then
    raise exception 'Akun aset harus 1-210 atau 1-220.' using errcode = '22023';
  end if;
  if p_funding_account_code not in ('1-100', '1-101', '1-105') then
    raise exception 'Sumber perolehan aset harus kas, bank, atau GoPay.' using errcode = '22023';
  end if;
  if exists (
    select 1 from public.assets
    where store_id = v_store_id and asset_code = upper(trim(p_asset_code))
  ) then
    raise exception 'Kode aset sudah dipakai.' using errcode = '23505';
  end if;

  insert into public.assets(
    store_id, asset_code, name, category, is_land, acquisition_date,
    in_service_date, acquisition_cost, salvage_value, useful_life_months,
    asset_account_code
  ) values (
    v_store_id,
    upper(trim(p_asset_code)),
    trim(p_name),
    trim(coalesce(p_category, '')),
    coalesce(p_is_land, false),
    p_acquisition_date,
    p_in_service_date,
    v_cost,
    case when p_is_land then 0 else v_salvage end,
    case when p_is_land then null else p_useful_life_months end,
    p_asset_account_code
  )
  returning id into v_asset_id;

  if p_record_acquisition and v_cost > 0 then
    v_asset_account_id := app.require_asset_account(v_store_id, p_asset_account_code);
    v_funding_account_id := app.require_asset_account(v_store_id, p_funding_account_code);
    v_journal := app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      jsonb_build_array(
        jsonb_build_object('account_id', v_asset_account_id, 'debit', v_cost),
        jsonb_build_object('account_id', v_funding_account_id, 'credit', v_cost)
      ),
      'ASSET_ACQUISITION',
      v_asset_id,
      'Perolehan aset ' || trim(p_name),
      p_acquisition_date,
      null,
      null,
      null
    );
    update public.assets
      set acquisition_journal_id = (v_journal ->> 'journal_id')::uuid,
          updated_at = now()
    where id = v_asset_id;
  end if;
  return jsonb_build_object(
    'status', 'OK',
    'asset_id', v_asset_id,
    'acquisition_journal_id', v_journal ->> 'journal_id'
  );
end;
$$;

create or replace function public.run_monthly_depreciation(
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
  v_period_status text;
  v_start date;
  v_end date;
  v_asset record;
  v_previous numeric(18,2);
  v_base numeric(18,2);
  v_amount numeric(18,2);
  v_accumulated numeric(18,2);
  v_expense_id uuid;
  v_accumulated_id uuid;
  v_journal jsonb;
  v_journal_id uuid;
  v_processed integer := 0;
  v_total numeric(18,2) := 0;
  v_source_type text;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_month < 1 or p_month > 12 then
    raise exception 'Bulan penyusutan tidak valid.' using errcode = '22023';
  end if;
  v_start := make_date(p_year, p_month, 1);
  v_end := (v_start + interval '1 month - 1 day')::date;
  v_period_id := app.ensure_month_period(v_store_id, v_start);
  select status into v_period_status from public.periods where id = v_period_id;
  if v_period_status = 'CLOSED' then
    raise exception 'Periode penyusutan sudah dikunci.' using errcode = '23514';
  end if;
  v_source_type := 'DEPRECIATION_' || to_char(v_start, 'YYYYMM');

  for v_asset in
    select * from public.assets
    where store_id = v_store_id
      and status = 'ACTIVE'
      and not is_land
      and in_service_date <= v_end
    order by asset_code
  loop
    if exists (
      select 1 from public.depreciation_entries
      where store_id = v_store_id and asset_id = v_asset.id and period_id = v_period_id
    ) then
      continue;
    end if;
    select coalesce(max(accumulated_amount), 0) into v_previous
    from public.depreciation_entries
    where store_id = v_store_id and asset_id = v_asset.id;
    v_base := greatest(v_asset.acquisition_cost - v_asset.salvage_value, 0);
    if v_previous >= v_base then
      continue;
    end if;
    v_amount := round(v_base / v_asset.useful_life_months, 2);
    v_amount := least(v_amount, v_base - v_previous);
    if v_amount <= 0 then
      continue;
    end if;
    v_accumulated := v_previous + v_amount;
    select id into v_expense_id from public.coa_accounts
    where store_id = v_store_id and code = v_asset.expense_account_code;
    select id into v_accumulated_id from public.coa_accounts
    where store_id = v_store_id and code = v_asset.accumulated_account_code;
    v_journal := app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      jsonb_build_array(
        jsonb_build_object(
          'account_id', v_expense_id,
          'debit', v_amount,
          'description', 'Penyusutan ' || v_asset.asset_code
        ),
        jsonb_build_object(
          'account_id', v_accumulated_id,
          'credit', v_amount,
          'description', 'Akumulasi penyusutan ' || v_asset.asset_code
        )
      ),
      v_source_type,
      v_asset.id,
      'Penyusutan ' || v_asset.name || ' ' || to_char(v_start, 'MM-YYYY'),
      v_end,
      null,
      null,
      null
    );
    v_journal_id := (v_journal ->> 'journal_id')::uuid;
    insert into public.depreciation_entries(
      store_id, asset_id, period_id, amount, accumulated_amount, journal_id
    ) values (
      v_store_id, v_asset.id, v_period_id, v_amount, v_accumulated, v_journal_id
    );
    v_processed := v_processed + 1;
    v_total := v_total + v_amount;
  end loop;

  return jsonb_build_object(
    'status', 'OK',
    'period_id', v_period_id,
    'processed_assets', v_processed,
    'total_depreciation', v_total
  );
end;
$$;

create or replace function public.run_depreciation_catch_up(
  p_through_year integer,
  p_through_month integer
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_start_date date;
  v_cursor date;
  v_end date;
  v_result jsonb;
  v_results jsonb := '[]'::jsonb;
  v_total numeric(18,2) := 0;
  v_processed integer := 0;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_through_month < 1 or p_through_month > 12 then
    raise exception 'Bulan catch-up penyusutan tidak valid.' using errcode = '22023';
  end if;
  select min(in_service_date) into v_start_date
  from public.assets
  where store_id = v_store_id and status = 'ACTIVE' and not is_land;
  if v_start_date is null then
    return jsonb_build_object('status', 'OK', 'periods', 0, 'processed_assets', 0, 'total_depreciation', 0);
  end if;
  v_cursor := date_trunc('month', v_start_date)::date;
  v_end := date_trunc('month', make_date(p_through_year, p_through_month, 1))::date;
  while v_cursor <= v_end loop
    v_result := public.run_monthly_depreciation(
      extract(year from v_cursor)::integer,
      extract(month from v_cursor)::integer
    );
    v_results := v_results || jsonb_build_array(v_result);
    v_total := v_total + coalesce((v_result ->> 'total_depreciation')::numeric, 0);
    v_processed := v_processed + coalesce((v_result ->> 'processed_assets')::integer, 0);
    v_cursor := (v_cursor + interval '1 month')::date;
  end loop;
  return jsonb_build_object(
    'status', 'OK',
    'periods', jsonb_array_length(v_results),
    'processed_assets', v_processed,
    'total_depreciation', v_total,
    'results', v_results
  );
end;
$$;

create or replace function public.dispose_asset(
  p_asset_id uuid,
  p_disposed_at date,
  p_proceeds numeric,
  p_account_code text,
  p_reason text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_asset record;
  v_accumulated numeric(18,2);
  v_book_value numeric(18,2);
  v_proceeds numeric(18,2) := round(coalesce(p_proceeds, 0), 2);
  v_difference numeric(18,2);
  v_cash_id uuid;
  v_accumulated_id uuid;
  v_asset_account_id uuid;
  v_gain_id uuid;
  v_loss_id uuid;
  v_lines jsonb := '[]'::jsonb;
  v_journal jsonb;
  v_journal_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if nullif(trim(coalesce(p_reason, '')), '') is null then
    raise exception 'Alasan pelepasan aset wajib diisi.' using errcode = '22023';
  end if;
  if v_proceeds < 0 then
    raise exception 'Hasil pelepasan tidak valid.' using errcode = '22023';
  end if;
  select * into v_asset from public.assets
  where id = p_asset_id and store_id = v_store_id
  for update;
  if v_asset.id is null then
    raise exception 'Aset tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_asset.status = 'DISPOSED' then
    return jsonb_build_object(
      'status', 'ALREADY_DISPOSED',
      'asset_id', v_asset.id,
      'journal_id', v_asset.disposal_journal_id
    );
  end if;
  select coalesce(max(accumulated_amount), 0) into v_accumulated
  from public.depreciation_entries
  where store_id = v_store_id and asset_id = v_asset.id;
  v_book_value := v_asset.acquisition_cost - v_accumulated;
  v_difference := v_proceeds - v_book_value;
  if v_proceeds > 0 then
    if p_account_code not in ('1-100', '1-101', '1-105') then
      raise exception 'Penerimaan pelepasan harus ke kas, bank, atau GoPay.' using errcode = '22023';
    end if;
    v_cash_id := app.require_asset_account(v_store_id, p_account_code);
    v_lines := v_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_cash_id, 'debit', v_proceeds)
    );
  end if;
  if v_accumulated > 0 then
    select id into v_accumulated_id from public.coa_accounts
    where store_id = v_store_id and code = v_asset.accumulated_account_code;
    v_lines := v_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_accumulated_id, 'debit', v_accumulated)
    );
  end if;
  select id into v_asset_account_id from public.coa_accounts
  where store_id = v_store_id and code = v_asset.asset_account_code;
  v_lines := v_lines || jsonb_build_array(
    jsonb_build_object('account_id', v_asset_account_id, 'credit', v_asset.acquisition_cost)
  );
  if v_difference < 0 then
    select id into v_loss_id from public.coa_accounts
    where store_id = v_store_id and code = '5-900';
    v_lines := v_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_loss_id, 'debit', -v_difference)
    );
  elsif v_difference > 0 then
    select id into v_gain_id from public.coa_accounts
    where store_id = v_store_id and code = '4-900';
    v_lines := v_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_gain_id, 'credit', v_difference)
    );
  end if;
  v_journal := app.post_journal_entry_internal(
    v_store_id,
    app.current_user_id(),
    v_lines,
    'ASSET_DISPOSAL',
    v_asset.id,
    'Pelepasan aset ' || v_asset.name,
    p_disposed_at,
    p_reason,
    null,
    null
  );
  v_journal_id := (v_journal ->> 'journal_id')::uuid;
  update public.assets
    set status = 'DISPOSED',
        disposed_at = p_disposed_at,
        disposal_proceeds = v_proceeds,
        disposal_journal_id = v_journal_id,
        updated_at = now()
  where id = v_asset.id;
  return jsonb_build_object(
    'status', 'OK',
    'asset_id', v_asset.id,
    'book_value', v_book_value,
    'gain_loss', v_difference,
    'journal_id', v_journal_id
  );
end;
$$;

create or replace function public.get_asset_register()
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
    'asset_id', asset.id,
    'asset_code', asset.asset_code,
    'name', asset.name,
    'category', asset.category,
    'is_land', asset.is_land,
    'acquisition_date', asset.acquisition_date,
    'in_service_date', asset.in_service_date,
    'acquisition_cost', asset.acquisition_cost,
    'salvage_value', asset.salvage_value,
    'useful_life_months', asset.useful_life_months,
    'accumulated_depreciation', coalesce(dep.accumulated_amount, 0),
    'book_value', asset.acquisition_cost - coalesce(dep.accumulated_amount, 0),
    'status', asset.status,
    'disposed_at', asset.disposed_at
  ) order by asset.asset_code), '[]'::jsonb)
  into v_rows
  from public.assets asset
  left join lateral (
    select accumulated_amount
    from public.depreciation_entries entry
    where entry.asset_id = asset.id and entry.store_id = asset.store_id
    order by entry.accumulated_amount desc, entry.created_at desc
    limit 1
  ) dep on true
  where asset.store_id = v_store_id;
  return jsonb_build_object('report_type', 'ASSET_REGISTER', 'rows', v_rows);
end;
$$;

create or replace function public.upsert_employee(
  p_employee_code text,
  p_name text,
  p_position text default '',
  p_base_salary numeric default 500000,
  p_allowance numeric default 0,
  p_deduction numeric default 0,
  p_is_active boolean default true,
  p_employee_id uuid default null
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
  if nullif(trim(coalesce(p_employee_code, '')), '') is null
     or nullif(trim(coalesce(p_name, '')), '') is null then
    raise exception 'Kode dan nama karyawan wajib diisi.' using errcode = '22023';
  end if;
  if coalesce(p_base_salary, 0) < 0 or coalesce(p_allowance, 0) < 0 or coalesce(p_deduction, 0) < 0
     or coalesce(p_deduction, 0) > coalesce(p_base_salary, 0) + coalesce(p_allowance, 0) then
    raise exception 'Komponen gaji tidak valid.' using errcode = '22023';
  end if;
  if p_employee_id is null then
    insert into public.employees(
      store_id, employee_code, name, position, base_salary, allowance, deduction, is_active
    ) values (
      v_store_id,
      upper(trim(p_employee_code)),
      trim(p_name),
      trim(coalesce(p_position, '')),
      round(coalesce(p_base_salary, 500000), 2),
      round(coalesce(p_allowance, 0), 2),
      round(coalesce(p_deduction, 0), 2),
      coalesce(p_is_active, true)
    )
    on conflict (store_id, employee_code) do update
      set name = excluded.name,
          position = excluded.position,
          base_salary = excluded.base_salary,
          allowance = excluded.allowance,
          deduction = excluded.deduction,
          is_active = excluded.is_active,
          updated_at = now()
    returning id into v_id;
  else
    update public.employees
      set employee_code = upper(trim(p_employee_code)),
          name = trim(p_name),
          position = trim(coalesce(p_position, '')),
          base_salary = round(coalesce(p_base_salary, 500000), 2),
          allowance = round(coalesce(p_allowance, 0), 2),
          deduction = round(coalesce(p_deduction, 0), 2),
          is_active = coalesce(p_is_active, true),
          updated_at = now()
    where id = p_employee_id and store_id = v_store_id
    returning id into v_id;
    if v_id is null then
      raise exception 'Karyawan tidak ditemukan.' using errcode = 'P0002';
    end if;
  end if;
  return jsonb_build_object('status', 'OK', 'employee_id', v_id);
end;
$$;

create or replace function public.create_payroll(
  p_employee_id uuid,
  p_year integer,
  p_month integer,
  p_base_salary numeric default null,
  p_allowance numeric default null,
  p_deduction numeric default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_employee record;
  v_period_id uuid;
  v_period_status text;
  v_id uuid;
  v_base numeric(18,2);
  v_allowance numeric(18,2);
  v_deduction numeric(18,2);
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select * into v_employee from public.employees
  where id = p_employee_id and store_id = v_store_id;
  if v_employee.id is null or not v_employee.is_active then
    raise exception 'Karyawan tidak aktif/tidak ditemukan.' using errcode = '23503';
  end if;
  v_period_id := app.ensure_month_period(v_store_id, make_date(p_year, p_month, 1));
  select status into v_period_status from public.periods where id = v_period_id;
  if v_period_status = 'CLOSED' then
    raise exception 'Periode payroll sudah dikunci.' using errcode = '23514';
  end if;
  v_base := round(coalesce(p_base_salary, v_employee.base_salary), 2);
  v_allowance := round(coalesce(p_allowance, v_employee.allowance), 2);
  v_deduction := round(coalesce(p_deduction, v_employee.deduction), 2);
  if v_base < 0 or v_allowance < 0 or v_deduction < 0 or v_deduction > v_base + v_allowance then
    raise exception 'Komponen payroll tidak valid.' using errcode = '22023';
  end if;
  begin
    insert into public.payrolls(
      store_id, employee_id, period_id, base_salary, allowance, deduction, created_by
    ) values (
      v_store_id, v_employee.id, v_period_id, v_base, v_allowance, v_deduction, app.current_user_id()
    )
    returning id into v_id;
  exception when unique_violation then
    raise exception 'Payroll karyawan untuk periode ini sudah ada.' using errcode = '23505';
  end;
  return jsonb_build_object(
    'status', 'OK',
    'payroll_id', v_id,
    'net_salary', v_base + v_allowance - v_deduction
  );
end;
$$;

create or replace function public.pay_payroll(
  p_payroll_id uuid,
  p_account_code text,
  p_paid_at timestamptz
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_payroll record;
  v_asset_id uuid;
  v_expense_id uuid;
  v_journal jsonb;
  v_journal_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select * into v_payroll from public.payrolls
  where id = p_payroll_id and store_id = v_store_id
  for update;
  if v_payroll.id is null then
    raise exception 'Payroll tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_payroll.status = 'PAID' then
    return jsonb_build_object(
      'status', 'ALREADY_PAID',
      'payroll_id', v_payroll.id,
      'journal_id', v_payroll.journal_id
    );
  end if;
  if v_payroll.status = 'VOID' then
    raise exception 'Payroll sudah void.' using errcode = '23514';
  end if;
  if p_account_code not in ('1-100', '1-105') then
    raise exception 'Pembayaran gaji dari Kas atau Bank.' using errcode = '22023';
  end if;
  if v_payroll.net_salary > 0 then
    v_asset_id := app.require_asset_account(v_store_id, p_account_code);
    select id into v_expense_id from public.coa_accounts
    where store_id = v_store_id and code = '5-301';
    v_journal := app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      jsonb_build_array(
        jsonb_build_object('account_id', v_expense_id, 'debit', v_payroll.net_salary),
        jsonb_build_object('account_id', v_asset_id, 'credit', v_payroll.net_salary)
      ),
      'PAYROLL',
      v_payroll.id,
      'Gaji karyawan periode ' || to_char(coalesce(p_paid_at, now()), 'MM-YYYY'),
      coalesce(p_paid_at::date, current_date),
      null,
      null,
      null
    );
    v_journal_id := (v_journal ->> 'journal_id')::uuid;
  end if;
  update public.payrolls
    set status = 'PAID',
        paid_at = coalesce(p_paid_at, now()),
        payment_account_code = p_account_code,
        journal_id = v_journal_id
  where id = v_payroll.id;
  return jsonb_build_object(
    'status', 'OK',
    'payroll_id', v_payroll.id,
    'net_salary', v_payroll.net_salary,
    'journal_id', v_journal_id
  );
end;
$$;

create or replace function public.get_payroll_slip(p_payroll_id uuid)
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
  select jsonb_build_object(
    'payroll_id', payroll.id,
    'employee_code', employee.employee_code,
    'employee_name', employee.name,
    'position', employee.position,
    'year', period.year,
    'month', period.month,
    'base_salary', payroll.base_salary,
    'allowance', payroll.allowance,
    'deduction', payroll.deduction,
    'net_salary', payroll.net_salary,
    'status', payroll.status,
    'paid_at', payroll.paid_at,
    'payment_account_code', payroll.payment_account_code,
    'journal_id', payroll.journal_id
  ) into v_result
  from public.payrolls payroll
  join public.employees employee on employee.id = payroll.employee_id
  join public.periods period on period.id = payroll.period_id
  where payroll.id = p_payroll_id and payroll.store_id = v_store_id;
  if v_result is null then
    raise exception 'Slip payroll tidak ditemukan.' using errcode = 'P0002';
  end if;
  return v_result;
end;
$$;

create or replace function public.get_payroll_history(p_year integer)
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
    'payroll_id', payroll.id,
    'employee_code', employee.employee_code,
    'employee_name', employee.name,
    'month', period.month,
    'base_salary', payroll.base_salary,
    'allowance', payroll.allowance,
    'deduction', payroll.deduction,
    'net_salary', payroll.net_salary,
    'status', payroll.status,
    'paid_at', payroll.paid_at
  ) order by period.month, employee.employee_code), '[]'::jsonb)
  into v_rows
  from public.payrolls payroll
  join public.employees employee on employee.id = payroll.employee_id
  join public.periods period on period.id = payroll.period_id
  where payroll.store_id = v_store_id and period.year = p_year;
  return jsonb_build_object('year', p_year, 'rows', v_rows);
end;
$$;

grant execute on function public.add_asset(text, text, text, boolean, date, date, numeric, integer, text, text, numeric, boolean) to authenticated;
grant execute on function public.run_monthly_depreciation(integer, integer) to authenticated;
grant execute on function public.run_depreciation_catch_up(integer, integer) to authenticated;
grant execute on function public.dispose_asset(uuid, date, numeric, text, text) to authenticated;
grant execute on function public.get_asset_register() to authenticated;
grant execute on function public.upsert_employee(text, text, text, numeric, numeric, numeric, boolean, uuid) to authenticated;
grant execute on function public.create_payroll(uuid, integer, integer, numeric, numeric, numeric) to authenticated;
grant execute on function public.pay_payroll(uuid, text, timestamptz) to authenticated;
grant execute on function public.get_payroll_slip(uuid) to authenticated;
grant execute on function public.get_payroll_history(integer) to authenticated;