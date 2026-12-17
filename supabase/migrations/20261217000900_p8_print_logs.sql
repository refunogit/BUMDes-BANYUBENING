-- P8: log server pencetakan/DUPLIKAT; antrean dan temp tetap lokal.

create table if not exists public.print_logs (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete restrict,
  device_id uuid references public.devices(id) on delete restrict,
  document_type text not null check (
    document_type in ('PENJUALAN', 'TAGIHAN_LISTRIK', 'TOKEN_LISTRIK', 'PULSA', 'PAKET_DATA', 'EWALLET')
  ),
  document_no text not null default '',
  duplicate boolean not null default false,
  printer_name text not null default '',
  status text not null check (status in ('QUEUED', 'PRINTED', 'FAILED')),
  error_message text,
  created_at timestamptz not null default now(),
  printed_at timestamptz
);
create index if not exists print_logs_store_created_idx
  on public.print_logs(store_id, created_at desc);
alter table public.print_logs enable row level security;
create policy print_logs_tenant_select on public.print_logs
for select to authenticated using (app.can_access_store(store_id));
grant select on public.print_logs to authenticated;

create or replace function public.record_print_event(
  p_document_type text,
  p_document_no text,
  p_duplicate boolean,
  p_printer_name text,
  p_status text,
  p_error_message text default null
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_id uuid;
  v_status text := upper(trim(coalesce(p_status, '')));
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if v_status not in ('QUEUED', 'PRINTED', 'FAILED') then
    raise exception 'Status cetak tidak valid.' using errcode = '22023';
  end if;
  insert into public.print_logs(
    store_id, device_id, document_type, document_no, duplicate,
    printer_name, status, error_message, printed_at
  ) values (
    v_store_id,
    app.current_device_id(),
    upper(trim(p_document_type)),
    left(coalesce(p_document_no, ''), 80),
    coalesce(p_duplicate, false),
    left(coalesce(p_printer_name, ''), 120),
    v_status,
    left(p_error_message, 500),
    case when v_status = 'PRINTED' then now() else null end
  )
  returning id into v_id;
  return jsonb_build_object('status', 'OK', 'id', v_id);
end;
$$;
grant execute on function public.record_print_event(text, text, boolean, text, text, text) to authenticated;