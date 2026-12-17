-- P13: tutup buku bulanan/tahunan, grace WIB, catch-up, dan reopen teraudit.

alter table public.closing_runs add column if not exists closing_journal_id uuid;
alter table public.periods add column if not exists closed_by uuid references public.users(id) on delete restrict;

drop function if exists app.post_journal_entry_internal(
  uuid, uuid, jsonb, text, uuid, text, date, text, text, uuid
);

create or replace function app.post_journal_entry_internal(
  p_store_id uuid,
  p_actor_id uuid,
  p_lines jsonb,
  p_source_type text,
  p_source_id uuid,
  p_description text,
  p_entry_date date,
  p_reason text default null,
  p_journal_no text default null,
  p_reversal_of uuid default null,
  p_period_override uuid default null,
  p_allow_closed boolean default false
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_period_id uuid;
  v_journal_id uuid;
  v_existing_id uuid;
  v_line jsonb;
  v_account_id uuid;
  v_account record;
  v_debit numeric(18,2);
  v_credit numeric(18,2);
  v_total_debit numeric(18,2) := 0;
  v_total_credit numeric(18,2) := 0;
  v_line_no integer := 0;
  v_no text;
  v_source_type text := upper(trim(coalesce(p_source_type, '')));
  v_period_status text;
begin
  if v_source_type = '' then
    raise exception 'Sumber jurnal wajib diisi.' using errcode = '22023';
  end if;
  if p_entry_date is null then
    raise exception 'Tanggal jurnal wajib diisi.' using errcode = '22023';
  end if;
  if p_lines is null or jsonb_typeof(p_lines) <> 'array' or jsonb_array_length(p_lines) < 2 then
    raise exception 'Jurnal minimal memiliki dua baris.' using errcode = '22023';
  end if;

  if p_source_id is not null then
    select id into v_existing_id
    from public.journals
    where store_id = p_store_id
      and source_type = v_source_type
      and source_id = p_source_id;
    if v_existing_id is not null then
      return jsonb_build_object(
        'status', 'OK',
        'idempotent', true,
        'journal_id', v_existing_id
      );
    end if;
  end if;

  if p_period_override is not null then
    select status into v_period_status
    from public.periods
    where store_id = p_store_id and id = p_period_override;
    if v_period_status is null then
      raise exception 'Periode jurnal tidak ditemukan.' using errcode = '23503';
    end if;
    if v_period_status = 'CLOSED' and not p_allow_closed then
      raise exception 'Periode sudah dikunci.' using errcode = '23514';
    end if;
    v_period_id := p_period_override;
  elsif p_allow_closed then
    v_period_id := app.ensure_month_period(p_store_id, p_entry_date);
  else
    v_period_id := app.require_open_period(p_store_id, p_entry_date);
  end if;

  if p_reversal_of is not null and exists (
    select 1 from public.journals
    where store_id = p_store_id and reversal_of = p_reversal_of
  ) then
    raise exception 'Jurnal sumber sudah pernah dibalik.' using errcode = '23505';
  end if;

  for v_line in select value from jsonb_array_elements(p_lines) loop
    v_account_id := null;
    if nullif(trim(coalesce(v_line ->> 'account_id', '')), '') is not null then
      v_account_id := (v_line ->> 'account_id')::uuid;
    elsif nullif(trim(coalesce(v_line ->> 'account_code', '')), '') is not null then
      select id into v_account_id
      from public.coa_accounts
      where store_id = p_store_id
        and code = trim(v_line ->> 'account_code');
    end if;

    select id, code, is_active, deleted_at into v_account
    from public.coa_accounts
    where store_id = p_store_id and id = v_account_id;
    if v_account.id is null or not v_account.is_active or v_account.deleted_at is not null then
      raise exception 'Akun jurnal tidak aktif atau bukan milik toko.' using errcode = '23503';
    end if;

    v_debit := round(coalesce((v_line ->> 'debit')::numeric, 0), 2);
    v_credit := round(coalesce((v_line ->> 'credit')::numeric, 0), 2);
    if v_debit < 0 or v_credit < 0 then
      raise exception 'Debit dan kredit tidak boleh negatif.' using errcode = '22023';
    end if;
    if not ((v_debit > 0 and v_credit = 0) or (v_credit > 0 and v_debit = 0)) then
      raise exception 'Setiap baris harus bernilai debit atau kredit secara eksklusif.'
        using errcode = '22023';
    end if;
    v_total_debit := v_total_debit + v_debit;
    v_total_credit := v_total_credit + v_credit;
  end loop;

  if v_total_debit <= 0 or v_total_debit <> v_total_credit then
    raise exception 'Jurnal tidak balance: debit %, kredit %.', v_total_debit, v_total_credit
      using errcode = '23514';
  end if;

  perform pg_advisory_xact_lock(hashtextextended(p_store_id::text || ':journal', 0));
  if nullif(trim(coalesce(p_journal_no, '')), '') is null then
    v_no := 'JRN-' || to_char(p_entry_date, 'YYYYMM') || '-' ||
      lpad((
        select count(*) + 1
        from public.journals
        where store_id = p_store_id
          and journal_no like 'JRN-' || to_char(p_entry_date, 'YYYYMM') || '-%'
      )::text, 6, '0');
  else
    v_no := trim(p_journal_no);
  end if;

  insert into public.journals(
    store_id, period_id, journal_no, journal_date, source_type, source_id,
    description, reason, created_by, reversal_of, posted_at
  ) values (
    p_store_id, v_period_id, v_no, p_entry_date, v_source_type, p_source_id,
    coalesce(p_description, ''), p_reason, p_actor_id, p_reversal_of, null
  )
  returning id into v_journal_id;

  for v_line in select value from jsonb_array_elements(p_lines) loop
    v_line_no := v_line_no + 1;
    v_account_id := null;
    if nullif(trim(coalesce(v_line ->> 'account_id', '')), '') is not null then
      v_account_id := (v_line ->> 'account_id')::uuid;
    else
      select id into v_account_id
      from public.coa_accounts
      where store_id = p_store_id and code = trim(v_line ->> 'account_code');
    end if;
    v_debit := round(coalesce((v_line ->> 'debit')::numeric, 0), 2);
    v_credit := round(coalesce((v_line ->> 'credit')::numeric, 0), 2);
    insert into public.journal_lines(
      journal_id, store_id, account_id, line_no, description, debit, credit
    ) values (
      v_journal_id,
      p_store_id,
      v_account_id,
      v_line_no,
      coalesce(v_line ->> 'description', ''),
      v_debit,
      v_credit
    );
  end loop;

  update public.journals set posted_at = now() where id = v_journal_id;

  return jsonb_build_object(
    'status', 'OK',
    'idempotent', false,
    'journal_id', v_journal_id,
    'journal_no', v_no,
    'total_debit', v_total_debit,
    'total_credit', v_total_credit
  );
end;
$$;

revoke all on function app.post_journal_entry_internal(
  uuid, uuid, jsonb, text, uuid, text, date, text, text, uuid, uuid, boolean
) from public, anon, authenticated;

create or replace function app.ensure_year_period(p_store_id uuid, p_year integer)
returns uuid
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_id uuid;
begin
  select id into v_id from public.periods
  where store_id = p_store_id and period_type = 'YEAR' and year = p_year;
  if v_id is not null then
    return v_id;
  end if;
  insert into public.periods(
    store_id, period_type, year, month, starts_on, ends_on, status
  ) values (
    p_store_id,
    'YEAR',
    p_year,
    null,
    make_date(p_year, 1, 1),
    make_date(p_year, 12, 31),
    'OPEN'
  )
  returning id into v_id;
  return v_id;
end;
$$;
revoke all on function app.ensure_year_period(uuid, integer) from public, anon, authenticated;

create or replace function app.record_closing_run(
  p_store_id uuid,
  p_period_id uuid,
  p_type text,
  p_status text,
  p_journal_id uuid,
  p_error text
)
returns uuid
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_id uuid;
begin
  insert into public.closing_runs(
    store_id, period_id, closing_type, status, closing_journal_id,
    completed_at, error_message
  ) values (
    p_store_id,
    p_period_id,
    p_type,
    p_status,
    p_journal_id,
    case when p_status = 'COMPLETED' then now() else null end,
    p_error
  )
  on conflict (store_id, period_id, closing_type) do update
    set status = excluded.status,
        closing_journal_id = coalesce(excluded.closing_journal_id, public.closing_runs.closing_journal_id),
        completed_at = excluded.completed_at,
        error_message = excluded.error_message
  returning id into v_id;
  return v_id;
end;
$$;
revoke all on function app.record_closing_run(uuid, uuid, text, text, uuid, text) from public, anon, authenticated;

create or replace function public.run_monthly_closing(
  p_year integer,
  p_month integer,
  p_force boolean default false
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
  v_end date;
  v_due timestamptz;
  v_run_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_month < 1 or p_month > 12 then
    raise exception 'Bulan tidak valid.' using errcode = '22023';
  end if;
  v_end := (make_date(p_year, p_month, 1) + interval '1 month - 1 day')::date;
  v_due := ((v_end + 1)::timestamp - interval '1 second') at time zone 'Asia/Jakarta';
  if now() < v_due and not p_force then
    return jsonb_build_object('status', 'NOT_DUE', 'period_end', v_end, 'due_at', v_due);
  end if;
  v_period_id := app.ensure_month_period(v_store_id, v_end);
  select * into v_period from public.periods
  where store_id = v_store_id and id = v_period_id
  for update;
  if v_period.status = 'CLOSED' then
    return jsonb_build_object(
      'status', 'ALREADY_CLOSED', 'period_id', v_period_id, 'period_end', v_end
    );
  end if;

  update public.periods
    set status = 'CLOSED',
        locked_at = now(),
        grace_until = null,
        closed_by = app.current_user_id(),
        updated_at = now()
  where id = v_period_id;
  v_run_id := app.record_closing_run(
    v_store_id, v_period_id, 'MONTH', 'COMPLETED', null, null
  );
  perform app.write_audit(
    v_store_id, app.current_user_id(), app.current_device_id(),
    'MONTH_CLOSED', 'period', v_period_id, null, null,
    jsonb_build_object('year', p_year, 'month', p_month, 'run_id', v_run_id),
    '{}'::jsonb
  );
  return jsonb_build_object(
    'status', 'OK',
    'period_id', v_period_id,
    'period_end', v_end,
    'closing_run_id', v_run_id
  );
end;
$$;

create or replace function public.begin_year_end_grace(p_year integer)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_year_period_id uuid;
  v_december_period_id uuid;
  v_grace_until timestamptz;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  v_year_period_id := app.ensure_year_period(v_store_id, p_year);
  v_december_period_id := app.ensure_month_period(v_store_id, make_date(p_year, 12, 31));
  v_grace_until := (make_date(p_year + 1, 1, 1) + interval '1 hour') at time zone 'Asia/Jakarta';

  update public.periods
    set status = 'GRACE', grace_until = v_grace_until, updated_at = now()
  where id in (v_year_period_id, v_december_period_id)
    and status <> 'CLOSED';
  perform app.record_closing_run(v_store_id, v_year_period_id, 'YEAR', 'RUNNING', null, null);
  return jsonb_build_object(
    'status', 'GRACE',
    'year_period_id', v_year_period_id,
    'december_period_id', v_december_period_id,
    'grace_until', v_grace_until
  );
end;
$$;

create or replace function public.run_yearly_closing(
  p_year integer,
  p_force boolean default false
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_year_period_id uuid;
  v_year_period record;
  v_month integer;
  v_month_result jsonb;
  v_revenue numeric(18,2) := 0;
  v_expense numeric(18,2) := 0;
  v_net numeric(18,2);
  v_income_summary_id uuid;
  v_retained_id uuid;
  v_lines jsonb := '[]'::jsonb;
  v_journal jsonb;
  v_journal_id uuid;
  v_run_id uuid;
  v_closing_source_id uuid := gen_random_uuid();
  v_grace_end timestamptz;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  v_year_period_id := app.ensure_year_period(v_store_id, p_year);
  select * into v_year_period from public.periods
  where store_id = v_store_id and id = v_year_period_id
  for update;
  if v_year_period.status = 'CLOSED' then
    return jsonb_build_object(
      'status', 'ALREADY_CLOSED', 'year_period_id', v_year_period_id
    );
  end if;
  v_grace_end := (make_date(p_year + 1, 1, 1) + interval '1 hour') at time zone 'Asia/Jakarta';
  if not p_force and now() < v_grace_end then
    return public.begin_year_end_grace(p_year);
  end if;

  -- Catch-up berurutan untuk seluruh bulan yang belum terkunci.
  for v_month in 1..12 loop
    v_month_result := public.run_monthly_closing(p_year, v_month, true);
    if v_month_result ->> 'status' not in ('OK', 'ALREADY_CLOSED') then
      raise exception 'Catch-up bulan % gagal: %', v_month, v_month_result;
    end if;
  end loop;

  select
    coalesce(sum(line.credit - line.debit) filter (where account.account_type = 'REVENUE'), 0),
    coalesce(sum(line.debit - line.credit) filter (where account.account_type = 'EXPENSE'), 0)
  into v_revenue, v_expense
  from public.journal_lines line
  join public.journals journal on journal.id = line.journal_id
  join public.coa_accounts account on account.id = line.account_id
  where line.store_id = v_store_id
    and journal.journal_date between make_date(p_year, 1, 1) and make_date(p_year, 12, 31)
    and journal.posted_at is not null;

  v_net := v_revenue - v_expense;
  select id into v_income_summary_id from public.coa_accounts
  where store_id = v_store_id and code = '3-900';
  select id into v_retained_id from public.coa_accounts
  where store_id = v_store_id and code = '3-300';
  if v_income_summary_id is null or v_retained_id is null then
    raise exception 'Akun penutup 3-900/3-300 tidak tersedia.' using errcode = '23503';
  end if;

  if v_revenue <> 0 then
    v_lines := v_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_income_summary_id, 'credit', v_revenue)
    );
    v_lines := v_lines || (
      select coalesce(jsonb_agg(jsonb_build_object(
        'account_id', account_id,
        'debit', amount,
        'description', 'Tutup pendapatan ' || account_code
      )), '[]'::jsonb)
      from (
        select
          account.id as account_id,
          account.code as account_code,
          sum(line.credit - line.debit) as amount
        from public.journal_lines line
        join public.journals journal on journal.id = line.journal_id
        join public.coa_accounts account on account.id = line.account_id
        where line.store_id = v_store_id
          and account.account_type = 'REVENUE'
          and journal.journal_date between make_date(p_year, 1, 1) and make_date(p_year, 12, 31)
          and journal.posted_at is not null
        group by account.id, account.code
        having sum(line.credit - line.debit) <> 0
      ) revenue_rows
    );
  end if;
  if v_expense <> 0 then
    v_lines := v_lines || (
      select coalesce(jsonb_agg(jsonb_build_object(
        'account_id', account_id,
        'credit', amount,
        'description', 'Tutup beban ' || account_code
      )), '[]'::jsonb)
      from (
        select
          account.id as account_id,
          account.code as account_code,
          sum(line.debit - line.credit) as amount
        from public.journal_lines line
        join public.journals journal on journal.id = line.journal_id
        join public.coa_accounts account on account.id = line.account_id
        where line.store_id = v_store_id
          and account.account_type = 'EXPENSE'
          and journal.journal_date between make_date(p_year, 1, 1) and make_date(p_year, 12, 31)
          and journal.posted_at is not null
        group by account.id, account.code
        having sum(line.debit - line.credit) <> 0
      ) expense_rows
    );
    v_lines := v_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_income_summary_id, 'debit', v_expense)
    );
  end if;
  if v_net > 0 then
    v_lines := v_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_income_summary_id, 'debit', v_net),
      jsonb_build_object('account_id', v_retained_id, 'credit', v_net)
    );
  elsif v_net < 0 then
    v_lines := v_lines || jsonb_build_array(
      jsonb_build_object('account_id', v_retained_id, 'debit', -v_net),
      jsonb_build_object('account_id', v_income_summary_id, 'credit', -v_net)
    );
  end if;

  if jsonb_array_length(v_lines) >= 2 then
    v_journal := app.post_journal_entry_internal(
      v_store_id,
      app.current_user_id(),
      v_lines,
      'CLOSING',
      v_closing_source_id,
      'Tutup buku tahunan ' || p_year,
      make_date(p_year, 12, 31),
      null,
      null,
      null,
      v_year_period_id,
      true
    );
    v_journal_id := (v_journal ->> 'journal_id')::uuid;
  end if;

  update public.periods
    set status = 'CLOSED',
        locked_at = now(),
        grace_until = null,
        closed_by = app.current_user_id(),
        updated_at = now()
  where id = v_year_period_id;
  v_run_id := app.record_closing_run(
    v_store_id, v_year_period_id, 'YEAR', 'COMPLETED', v_journal_id, null
  );
  perform app.write_audit(
    v_store_id, app.current_user_id(), app.current_device_id(),
    'YEAR_CLOSED', 'period', v_year_period_id, null, null,
    jsonb_build_object(
      'year', p_year, 'revenue', v_revenue, 'expense', v_expense,
      'net_income', v_net, 'closing_journal_id', v_journal_id, 'run_id', v_run_id
    ),
    '{}'::jsonb
  );
  return jsonb_build_object(
    'status', 'OK',
    'year_period_id', v_year_period_id,
    'revenue', v_revenue,
    'expense', v_expense,
    'net_income', v_net,
    'closing_journal_id', v_journal_id,
    'closing_run_id', v_run_id
  );
end;
$$;

create or replace function public.reopen_period(
  p_period_id uuid,
  p_reason text,
  p_approval_password text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_period record;
  v_closing record;
  v_lines jsonb;
  v_reversal jsonb;
  v_current_period_id uuid;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if nullif(trim(coalesce(p_reason, '')), '') is null then
    raise exception 'Alasan buka periode wajib diisi.' using errcode = '22023';
  end if;
  perform app.require_approval(v_store_id, p_approval_password, 'buka periode');
  select * into v_period from public.periods
  where store_id = v_store_id and id = p_period_id
  for update;
  if v_period.id is null then
    raise exception 'Periode tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_period.status = 'OPEN' then
    return jsonb_build_object('status', 'ALREADY_OPEN', 'period_id', v_period.id);
  end if;

  if v_period.period_type = 'YEAR' then
    select * into v_closing from public.journals
    where store_id = v_store_id
      and source_type = 'CLOSING'
      and period_id = v_period.id
      and posted_at is not null
      and not exists (
        select 1 from public.journals reversal
        where reversal.store_id = v_store_id and reversal.reversal_of = public.journals.id
      )
    order by created_at desc
    limit 1;
    if v_closing.id is not null then
      select jsonb_agg(jsonb_build_object(
        'account_id', line.account_id,
        'debit', line.credit,
        'credit', line.debit,
        'description', 'Buka periode: ' || line.description
      ) order by line.line_no)
      into v_lines
      from public.journal_lines line
      where line.journal_id = v_closing.id;
      v_reversal := app.post_journal_entry_internal(
        v_store_id,
        app.current_user_id(),
        v_lines,
        'CLOSING_REVERSAL',
        v_closing.id,
        'Pembalik tutup tahun karena reopen',
        make_date(v_period.year, 12, 31),
        trim(p_reason),
        null,
        v_closing.id,
        v_period.id,
        true
      );
    end if;
  end if;

  if v_period.period_type = 'YEAR' then
    update public.periods
      set status = 'OPEN',
          locked_at = null,
          grace_until = null,
          reopened_at = now(),
          reopen_reason = trim(p_reason),
          updated_at = now()
    where store_id = v_store_id
      and period_type = 'MONTH'
      and year = v_period.year;
  end if;
  update public.periods
    set status = 'OPEN',
        locked_at = null,
        grace_until = null,
        reopened_at = now(),
        reopen_reason = trim(p_reason),
        updated_at = now()
  where id = v_period.id;
  perform app.write_audit(
    v_store_id, app.current_user_id(), app.current_device_id(),
    'PERIOD_REOPENED', 'period', v_period.id, trim(p_reason),
    jsonb_build_object('status', v_period.status),
    jsonb_build_object('status', 'OPEN', 'reversal', v_reversal),
    '{}'::jsonb
  );
  return jsonb_build_object(
    'status', 'OK',
    'period_id', v_period.id,
    'reversal_journal_id', v_reversal ->> 'journal_id'
  );
end;
$$;

create or replace function public.get_closing_dashboard(p_year integer)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_months jsonb;
  v_year jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'period_id', id,
    'month', month,
    'status', status,
    'starts_on', starts_on,
    'ends_on', ends_on,
    'grace_until', grace_until,
    'locked_at', locked_at,
    'reopened_at', reopened_at
  ) order by month), '[]'::jsonb)
  into v_months
  from public.periods
  where store_id = v_store_id and period_type = 'MONTH' and year = p_year;
  select jsonb_build_object(
    'period_id', id,
    'status', status,
    'grace_until', grace_until,
    'locked_at', locked_at,
    'reopened_at', reopened_at
  ) into v_year
  from public.periods
  where store_id = v_store_id and period_type = 'YEAR' and year = p_year;
  return jsonb_build_object(
    'year', p_year,
    'months', v_months,
    'year_period', v_year
  );
end;
$$;

grant execute on function public.run_monthly_closing(integer, integer, boolean) to authenticated;
grant execute on function public.begin_year_end_grace(integer) to authenticated;
grant execute on function public.run_yearly_closing(integer, boolean) to authenticated;
grant execute on function public.reopen_period(uuid, text, text) to authenticated;
grant execute on function public.get_closing_dashboard(integer) to authenticated;