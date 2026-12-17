-- P16/M21: rotasi first-open verify-before-delete, arsip, dan kompaksi.

-- Kompaksi terkendali adalah satu-satunya jalur penghapus buku besar lama;
-- arsip terverifikasi + year_summaries ditulis dalam transaksi yang sama.
create or replace function app.prevent_mutation()
returns trigger
language plpgsql
as $$
begin
  if current_setting('app.allow_year_compaction', true) = 'on'
     and tg_table_name in ('journals', 'journal_lines') then
    if tg_op = 'DELETE' then
      return old;
    end if;
    if tg_op = 'UPDATE' then
      return new;
    end if;
  end if;
  raise exception 'Tabel % bersifat append-only', tg_table_name using errcode = '55000';
end;
$$;

create or replace function public.begin_drive_rotation(
  p_current_year integer,
  p_trigger_type text default 'FIRST_OPEN'
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_trigger text := upper(trim(coalesce(p_trigger_type, 'FIRST_OPEN')));
  v_previous_year integer := p_current_year - 1;
  v_year_period record;
  v_close_result jsonb;
  v_run record;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_current_year < 2001 or p_current_year > 2200 then
    raise exception 'Tahun rotasi tidak valid.' using errcode = '22023';
  end if;
  if v_trigger not in ('FIRST_OPEN', 'MANUAL') then
    raise exception 'Jenis pemicu rotasi tidak valid.' using errcode = '22023';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text || ':rotation:' || p_current_year, 0));

  -- Urutan wajib (1): catch-up tutup buku tahunan bila terlewat.
  select * into v_year_period from public.periods
  where store_id = v_store_id and period_type = 'YEAR' and year = v_previous_year;
  if v_year_period.id is null or v_year_period.status <> 'CLOSED' then
    v_close_result := public.run_yearly_closing(v_previous_year, true);
  end if;

  insert into public.rotation_runs(store_id, fiscal_year, trigger_type, status, verification_status)
  values (v_store_id, p_current_year, v_trigger, 'RUNNING', 'PENDING')
  on conflict (store_id, fiscal_year, trigger_type) do update
    set status = case
          when public.rotation_runs.status = 'COMPLETED' then 'COMPLETED'
          when public.rotation_runs.status = 'VERIFIED' then 'VERIFIED'
          else 'RUNNING'
        end,
        started_at = case
          when public.rotation_runs.status = 'COMPLETED' then public.rotation_runs.started_at
          else now()
        end
  returning * into v_run;

  return jsonb_build_object(
    'status', 'OK',
    'run_id', v_run.id,
    'current_year', p_current_year,
    'previous_year', v_previous_year,
    'trigger_type', v_trigger,
    'run_status', v_run.status,
    'verification_status', v_run.verification_status,
    'catch_up_closing', coalesce(v_close_result, jsonb_build_object('status', 'ALREADY_CLOSED')),
    'delete_through_year', p_current_year - 2,
    'recap_verified', v_run.verification_status = 'VERIFIED'
  );
end;
$$;

create or replace function public.verify_rotation_recap(
  p_run_id uuid,
  p_drive_file_id text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_run record;
  v_file record;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select * into v_run from public.rotation_runs
  where id = p_run_id and store_id = v_store_id
  for update;
  if v_run.id is null then
    raise exception 'Run rotasi tidak ditemukan.' using errcode = 'P0002';
  end if;
  select * into v_file from public.drive_files
  where store_id = v_store_id
    and drive_file_id = p_drive_file_id
    and permanently_deleted_at is null;
  if v_file.id is null then
    raise exception 'Rekap tahun lalu belum terunggah ke Drive.' using errcode = '23503';
  end if;
  if v_file.fiscal_year <> v_run.fiscal_year - 1
     or v_file.category <> 'LAPORAN'
     or v_file.verified_at is null
     or v_file.size_bytes <= 0
     or nullif(trim(coalesce(v_file.checksum, '')), '') is null then
    raise exception 'Rekap tahun lalu belum terverifikasi utuh (checksum/size).' using errcode = '23514';
  end if;
  update public.rotation_runs
    set verification_status = 'VERIFIED',
        status = case when status = 'COMPLETED' then 'COMPLETED' else 'VERIFIED' end,
        details = details || jsonb_build_object(
          'previous_year_recap_drive_file_id', v_file.drive_file_id,
          'previous_year_recap_size', v_file.size_bytes,
          'previous_year_recap_checksum', v_file.checksum,
          'verified_at', now()
        )
  where id = v_run.id;
  return jsonb_build_object(
    'status', 'VERIFIED',
    'run_id', v_run.id,
    'drive_file_id', v_file.drive_file_id,
    'fiscal_year', v_file.fiscal_year,
    'size_bytes', v_file.size_bytes,
    'checksum', v_file.checksum
  );
end;
$$;

create or replace function public.get_rotation_delete_candidates(p_run_id uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_run record;
  v_rows jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select * into v_run from public.rotation_runs
  where id = p_run_id and store_id = v_store_id;
  if v_run.id is null then
    raise exception 'Run rotasi tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_run.verification_status <> 'VERIFIED' then
    raise exception 'Rotasi ditolak: verifikasi rekap tahun lalu belum lulus.' using errcode = '23514';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'id', file.id,
    'drive_file_id', file.drive_file_id,
    'fiscal_year', file.fiscal_year,
    'category', file.category,
    'file_name', file.file_name,
    'size_bytes', file.size_bytes,
    'checksum', file.checksum
  ) order by file.fiscal_year, file.file_name), '[]'::jsonb)
  into v_rows
  from public.drive_files file
  where file.store_id = v_store_id
    and file.is_permanent = false
    and file.fiscal_year <= v_run.fiscal_year - 2
    and file.permanently_deleted_at is null;
  return jsonb_build_object('run_id', v_run.id, 'rows', v_rows);
end;
$$;

create or replace function public.mark_rotation_files_deleted(
  p_run_id uuid,
  p_drive_file_ids text[]
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_run record;
  v_count integer := 0;
  v_bytes bigint := 0;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select * into v_run from public.rotation_runs
  where id = p_run_id and store_id = v_store_id
  for update;
  if v_run.id is null then
    raise exception 'Run rotasi tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_run.verification_status <> 'VERIFIED' then
    raise exception 'Penghapusan tanpa verifikasi rekap ditolak.' using errcode = '23514';
  end if;
  with candidates as (
    select id, size_bytes
    from public.drive_files
    where store_id = v_store_id
      and drive_file_id = any(coalesce(p_drive_file_ids, array[]::text[]))
      and is_permanent = false
      and fiscal_year <= v_run.fiscal_year - 2
      and permanently_deleted_at is null
  ), updated as (
    update public.drive_files file
      set permanently_deleted_at = now()
    from candidates
    where file.id = candidates.id
    returning candidates.size_bytes
  )
  select count(*), coalesce(sum(size_bytes), 0) into v_count, v_bytes from updated;
  update public.rotation_runs
    set files_deleted = files_deleted + v_count,
        bytes_freed = bytes_freed + v_bytes,
        details = details || jsonb_build_object('last_delete_at', now())
  where id = v_run.id;
  return jsonb_build_object(
    'status', 'OK',
    'run_id', v_run.id,
    'files_deleted_now', v_count,
    'bytes_freed_now', v_bytes
  );
end;
$$;

create or replace function public.prepare_year_compaction(
  p_year integer,
  p_current_year integer
)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_year_start date := make_date(p_year, 1, 1);
  v_year_end date := make_date(p_year, 12, 31);
  v_accounts jsonb;
  v_journals jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_year > p_current_year - 2 then
    raise exception 'Kompaksi hanya untuk tahun <= current-2.' using errcode = '23514';
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'account_id', account.id,
    'code', account.code,
    'name', account.name,
    'opening_balance', coalesce(opening.balance, 0),
    'debit_total', coalesce(movement.debit_total, 0),
    'credit_total', coalesce(movement.credit_total, 0),
    'closing_balance', coalesce(opening.balance, 0)
      + coalesce(movement.debit_total, 0) - coalesce(movement.credit_total, 0)
  ) order by account.code), '[]'::jsonb)
  into v_accounts
  from public.coa_accounts account
  left join lateral (
    select coalesce(sum(line.debit - line.credit), 0) as balance
    from public.journal_lines line
    join public.journals journal on journal.id = line.journal_id
    where line.store_id = v_store_id
      and line.account_id = account.id
      and journal.posted_at is not null
      and journal.journal_date < v_year_start
  ) opening on true
  left join lateral (
    select
      coalesce(sum(line.debit), 0) as debit_total,
      coalesce(sum(line.credit), 0) as credit_total
    from public.journal_lines line
    join public.journals journal on journal.id = line.journal_id
    where line.store_id = v_store_id
      and line.account_id = account.id
      and journal.posted_at is not null
      and journal.journal_date between v_year_start and v_year_end
  ) movement on true
  where account.store_id = v_store_id;

  select coalesce(jsonb_agg(jsonb_build_object(
    'journal_id', journal.id,
    'journal_no', journal.journal_no,
    'journal_date', journal.journal_date,
    'source_type', journal.source_type,
    'source_id', journal.source_id,
    'description', journal.description,
    'reason', journal.reason,
    'reversal_of', journal.reversal_of,
    'lines', (
      select coalesce(jsonb_agg(jsonb_build_object(
        'line_no', line.line_no,
        'account_id', line.account_id,
        'account_code', account.code,
        'description', line.description,
        'debit', line.debit,
        'credit', line.credit
      ) order by line.line_no), '[]'::jsonb)
      from public.journal_lines line
      join public.coa_accounts account on account.id = line.account_id
      where line.journal_id = journal.id and line.store_id = v_store_id
    )
  ) order by journal.journal_date, journal.journal_no), '[]'::jsonb)
  into v_journals
  from public.journals journal
  where journal.store_id = v_store_id
    and journal.journal_date between v_year_start and v_year_end;

  return jsonb_build_object(
    'archive_type', 'BUMDES_YEAR_COMPACTION',
    'version', 1,
    'fiscal_year', p_year,
    'generated_at', now(),
    'accounts', v_accounts,
    'journals', v_journals
  );
end;
$$;

create or replace function public.complete_year_compaction(
  p_year integer,
  p_current_year integer,
  p_archive_drive_file_id text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_year_start date := make_date(p_year, 1, 1);
  v_year_end date := make_date(p_year, 12, 31);
  v_archive record;
  v_deleted_lines integer := 0;
  v_deleted_journals integer := 0;
  v_summary_count integer := 0;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_year > p_current_year - 2 then
    raise exception 'Kompaksi hanya untuk tahun <= current-2.' using errcode = '23514';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(v_store_id::text || ':compact:' || p_year, 0));
  perform set_config('app.allow_year_compaction', 'on', true);
  select * into v_archive from public.drive_files
  where store_id = v_store_id
    and drive_file_id = p_archive_drive_file_id
    and permanently_deleted_at is null
  for update;
  if v_archive.id is null
     or v_archive.fiscal_year <> p_year
     or v_archive.category <> 'ARSIP'
     or v_archive.verified_at is null
     or v_archive.size_bytes <= 0
     or nullif(trim(coalesce(v_archive.checksum, '')), '') is null then
    raise exception 'Arsip kompaksi belum terunggah/terverifikasi utuh.' using errcode = '23514';
  end if;

  insert into public.year_summaries(
    store_id, fiscal_year, account_id, opening_balance,
    debit_total, credit_total, closing_balance,
    archive_drive_file_id, verified_at
  )
  select
    v_store_id,
    p_year,
    account.id,
    coalesce(opening.balance, 0),
    coalesce(movement.debit_total, 0),
    coalesce(movement.credit_total, 0),
    coalesce(opening.balance, 0)
      + coalesce(movement.debit_total, 0) - coalesce(movement.credit_total, 0),
    v_archive.id,
    v_archive.verified_at
  from public.coa_accounts account
  left join lateral (
    select coalesce(sum(line.debit - line.credit), 0) as balance
    from public.journal_lines line
    join public.journals journal on journal.id = line.journal_id
    where line.store_id = v_store_id
      and line.account_id = account.id
      and journal.posted_at is not null
      and journal.journal_date < v_year_start
  ) opening on true
  left join lateral (
    select
      coalesce(sum(line.debit), 0) as debit_total,
      coalesce(sum(line.credit), 0) as credit_total
    from public.journal_lines line
    join public.journals journal on journal.id = line.journal_id
    where line.store_id = v_store_id
      and line.account_id = account.id
      and journal.posted_at is not null
      and journal.journal_date between v_year_start and v_year_end
  ) movement on true
  where account.store_id = v_store_id
  on conflict (store_id, fiscal_year, account_id) do update
    set opening_balance = excluded.opening_balance,
        debit_total = excluded.debit_total,
        credit_total = excluded.credit_total,
        closing_balance = excluded.closing_balance,
        archive_drive_file_id = excluded.archive_drive_file_id,
        verified_at = excluded.verified_at;
  get diagnostics v_summary_count = row_count;

  -- Putuskan referensi reversal lintas tahun; arsip tetap memuat rantai aslinya.
  update public.journals newer
    set reversal_of = null
  from public.journals older
  where newer.reversal_of = older.id
    and older.store_id = v_store_id
    and older.journal_date between v_year_start and v_year_end
    and not (newer.journal_date between v_year_start and v_year_end);

  with target as (
    select id from public.journals
    where store_id = v_store_id
      and journal_date between v_year_start and v_year_end
  ), deleted_lines as (
    delete from public.journal_lines line
    using target
    where line.journal_id = target.id and line.store_id = v_store_id
    returning line.id
  ), deleted_journals as (
    delete from public.journals journal
    using target
    where journal.id = target.id and journal.store_id = v_store_id
    returning journal.id
  )
  select
    (select count(*) from deleted_lines),
    (select count(*) from deleted_journals)
  into v_deleted_lines, v_deleted_journals;

  return jsonb_build_object(
    'status', 'COMPACTED',
    'fiscal_year', p_year,
    'summaries', v_summary_count,
    'deleted_lines', v_deleted_lines,
    'deleted_journals', v_deleted_journals,
    'archive_drive_file_id', v_archive.drive_file_id,
    'read_only_archive', true
  );
end;
$$;

create or replace function public.finish_drive_rotation(
  p_run_id uuid,
  p_compacted_years integer[] default array[]::integer[]
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_run record;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select * into v_run from public.rotation_runs
  where id = p_run_id and store_id = v_store_id
  for update;
  if v_run.id is null then
    raise exception 'Run rotasi tidak ditemukan.' using errcode = 'P0002';
  end if;
  if v_run.verification_status <> 'VERIFIED' then
    raise exception 'Rotasi belum terverifikasi.' using errcode = '23514';
  end if;
  update public.rotation_runs
    set status = 'COMPLETED',
        completed_at = now(),
        details = details || jsonb_build_object('compacted_years', coalesce(p_compacted_years, array[]::integer[]))
  where id = v_run.id;
  return jsonb_build_object(
    'status', 'COMPLETED',
    'run_id', v_run.id,
    'files_deleted', v_run.files_deleted,
    'bytes_freed', v_run.bytes_freed,
    'compacted_years', coalesce(p_compacted_years, array[]::integer[])
  );
end;
$$;

create or replace function public.get_rotation_history()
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
    'run_id', run.id,
    'fiscal_year', run.fiscal_year,
    'trigger_type', run.trigger_type,
    'status', run.status,
    'verification_status', run.verification_status,
    'files_deleted', run.files_deleted,
    'bytes_freed', run.bytes_freed,
    'started_at', run.started_at,
    'completed_at', run.completed_at,
    'details', run.details
  ) order by run.started_at desc), '[]'::jsonb)
  into v_rows
  from public.rotation_runs run
  where run.store_id = v_store_id;
  return jsonb_build_object('rows', v_rows);
end;
$$;

create or replace function public.get_compaction_years(p_current_year integer)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_years jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  select coalesce(jsonb_agg(year order by year), '[]'::jsonb)
  into v_years
  from (
    select distinct period.year
    from public.periods period
    join public.journals journal on journal.period_id = period.id
    where period.store_id = v_store_id
      and period.period_type = 'MONTH'
      and period.year <= p_current_year - 2
    union
    select distinct fiscal_year
    from public.year_summaries
    where store_id = v_store_id
      and fiscal_year <= p_current_year - 2
  ) years;
  return jsonb_build_object('current_year', p_current_year, 'years', v_years);
end;
$$;

grant execute on function public.begin_drive_rotation(integer, text) to authenticated;
grant execute on function public.verify_rotation_recap(uuid, text) to authenticated;
grant execute on function public.get_rotation_delete_candidates(uuid) to authenticated;
grant execute on function public.mark_rotation_files_deleted(uuid, text[]) to authenticated;
grant execute on function public.prepare_year_compaction(integer, integer) to authenticated;
grant execute on function public.complete_year_compaction(integer, integer, text) to authenticated;
grant execute on function public.finish_drive_rotation(uuid, integer[]) to authenticated;
grant execute on function public.get_rotation_history() to authenticated;
grant execute on function public.get_compaction_years(integer) to authenticated;