-- P5: mesin jurnal server, COA tambahan, idempotensi sumber, dan reversal.

alter table public.journals add column if not exists journal_date date;
update public.journals set journal_date = coalesce(posted_at::date, created_at::date) where journal_date is null;
alter table public.journals alter column journal_date set not null;
alter table public.journals alter column journal_date set default current_date;

create unique index journals_store_source_unique_idx
  on public.journals(store_id, source_type, source_id)
  where source_id is not null;

create or replace function app.require_open_period(p_store_id uuid, p_date date)
returns uuid
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_period_id uuid;
  v_status text;
begin
  v_period_id := app.ensure_month_period(p_store_id, p_date);
  select status into v_status
  from public.periods
  where store_id = p_store_id and id = v_period_id
  for update;

  if v_status = 'CLOSED' then
    raise exception 'Periode % sudah dikunci.', to_char(p_date, 'MM-YYYY')
      using errcode = '23514';
  end if;
  if v_status = 'GRACE' and exists (
    select 1 from public.periods
    where store_id = p_store_id and id = v_period_id
      and grace_until is not null and grace_until < now()
  ) then
    raise exception 'Masa grace periode % sudah berakhir.', to_char(p_date, 'MM-YYYY')
      using errcode = '23514';
  end if;
  return v_period_id;
end;
$$;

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
  p_reversal_of uuid default null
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

  v_period_id := app.require_open_period(p_store_id, p_entry_date);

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

create or replace function public.add_coa_account(
  p_code text,
  p_name text,
  p_account_type text,
  p_normal_balance text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_id uuid;
  v_code text := upper(trim(coalesce(p_code, '')));
  v_type text := upper(trim(coalesce(p_account_type, '')));
  v_normal text := upper(trim(coalesce(p_normal_balance, '')));
  v_expected text;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if v_code !~ '^[1-9]-[0-9]{3}$' then
    raise exception 'Kode akun harus berformat 1-000.' using errcode = '22023';
  end if;
  if v_type not in ('ASSET', 'LIABILITY', 'EQUITY', 'REVENUE', 'EXPENSE') then
    raise exception 'Tipe akun tidak valid.' using errcode = '22023';
  end if;
  if v_normal not in ('DEBIT', 'CREDIT') then
    raise exception 'Saldo normal tidak valid.' using errcode = '22023';
  end if;
  v_expected := case
    when v_code = '1-290' then 'CREDIT'
    when v_code = '3-200' then 'DEBIT'
    when v_type in ('ASSET', 'EXPENSE') then 'DEBIT'
    else 'CREDIT'
  end;
  if v_normal <> v_expected then
    raise exception 'Saldo normal akun % seharusnya %.', v_code, v_expected
      using errcode = '22023';
  end if;

  insert into public.coa_accounts(
    store_id, code, name, account_type, normal_balance, is_system
  ) values (
    v_store_id, v_code, trim(p_name), v_type, v_normal, false
  )
  on conflict (store_id, code) do nothing
  returning id into v_id;

  if v_id is null then
    select id into v_id from public.coa_accounts
    where store_id = v_store_id and code = v_code;
    return jsonb_build_object('status', 'EXISTS', 'account_id', v_id, 'code', v_code);
  end if;

  return jsonb_build_object('status', 'OK', 'account_id', v_id, 'code', v_code);
end;
$$;

create or replace function public.post_journal_entry(
  p_lines jsonb,
  p_source_type text,
  p_source_id uuid,
  p_description text,
  p_entry_date date,
  p_reason text default null,
  p_journal_no text default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  return app.post_journal_entry_internal(
    v_store_id,
    app.current_user_id(),
    p_lines,
    p_source_type,
    p_source_id,
    p_description,
    p_entry_date,
    p_reason,
    p_journal_no,
    null
  );
end;
$$;

create or replace function public.reverse_journal(
  p_journal_id uuid,
  p_reason text,
  p_entry_date date default current_date
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_source record;
  v_lines jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if nullif(trim(coalesce(p_reason, '')), '') is null then
    raise exception 'Alasan pembalik wajib diisi.' using errcode = '22023';
  end if;

  select * into v_source
  from public.journals
  where store_id = v_store_id and id = p_journal_id
  for update;
  if v_source.id is null or v_source.posted_at is null then
    raise exception 'Jurnal yang sudah diposting tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_source.reversal_of is not null then
    raise exception 'Jurnal pembalik tidak dapat dibalik lagi.' using errcode = '22023';
  end if;

  select jsonb_agg(
    jsonb_build_object(
      'account_id', line.account_id,
      'debit', line.credit,
      'credit', line.debit,
      'description', 'Pembalik: ' || line.description
    )
    order by line.line_no
  ) into v_lines
  from public.journal_lines line
  where line.journal_id = p_journal_id and line.store_id = v_store_id;

  return app.post_journal_entry_internal(
    v_store_id,
    app.current_user_id(),
    v_lines,
    v_source.source_type || '_REVERSAL',
    p_journal_id,
    'Pembalik ' || v_source.journal_no,
    p_entry_date,
    trim(p_reason),
    null,
    p_journal_id
  );
end;
$$;

grant execute on function app.require_open_period(uuid, date) to authenticated;
grant execute on function public.add_coa_account(text, text, text, text) to authenticated;
grant execute on function public.post_journal_entry(jsonb, text, uuid, text, date, text, text) to authenticated;
grant execute on function public.reverse_journal(uuid, text, date) to authenticated;
revoke all on function app.post_journal_entry_internal(uuid, uuid, jsonb, text, uuid, text, date, text, text, uuid) from public;

drop trigger if exists journals_prevent_posted_mutation on public.journals;
create trigger journals_prevent_posted_mutation
before update or delete on public.journals
for each row when (old.posted_at is not null)
execute function app.prevent_mutation();

drop trigger if exists journal_lines_prevent_posted_mutation on public.journal_lines;
create trigger journal_lines_prevent_posted_mutation
before update or delete on public.journal_lines
for each row execute function app.prevent_mutation();

-- Trigger di atas tidak boleh menghalangi posting awal (posted_at NULL -> timestamp).
drop trigger journals_prevent_posted_mutation on public.journals;
create trigger journals_prevent_posted_mutation
before delete on public.journals
for each row when (old.posted_at is not null)
execute function app.prevent_mutation();
create trigger journals_prevent_posted_update
before update on public.journals
for each row when (
  old.posted_at is not null
  and (new.journal_no, new.source_type, new.source_id, new.period_id, new.reversal_of)
      is distinct from
      (old.journal_no, old.source_type, old.source_id, old.period_id, old.reversal_of)
)
execute function app.prevent_mutation();