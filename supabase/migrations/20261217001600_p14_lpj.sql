-- P14/M16: sumber data LPJ 28 halaman, tanpa cover/bukti.

create or replace function public.get_lpj_bundle(p_year integer)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_store_id uuid := app.current_store_id();
  v_month integer;
  v_start date;
  v_end date;
  v_months jsonb := '[]'::jsonb;
  v_tax_pades jsonb;
  v_annual_income jsonb;
  v_annual_balance jsonb;
begin
  if v_store_id is null or not app.is_active_device() then
    raise exception 'Sesi atau perangkat tidak aktif.' using errcode = '42501';
  end if;
  if p_year < 2000 or p_year > 2100 then
    raise exception 'Tahun LPJ tidak valid.' using errcode = '22023';
  end if;
  for v_month in 1..12 loop
    v_start := make_date(p_year, v_month, 1);
    v_end := (v_start + interval '1 month - 1 day')::date;
    v_months := v_months || jsonb_build_array(jsonb_build_object(
      'month', v_month,
      'period_start', v_start,
      'period_end', v_end,
      'income_statement', public.get_income_statement(v_start, v_end),
      'balance_sheet', public.get_balance_sheet(v_end)
    ));
  end loop;
  v_tax_pades := public.get_tax_pades_recap(p_year);
  v_annual_income := public.get_income_statement(
    make_date(p_year, 1, 1),
    make_date(p_year, 12, 31)
  );
  v_annual_balance := public.get_balance_sheet(make_date(p_year, 12, 31));
  return jsonb_build_object(
    'report_type', 'LPJ',
    'year', p_year,
    'page_count', 28,
    'sections', jsonb_build_array(
      '12 Laba Rugi bulanan',
      '12 Neraca bulanan',
      'Rekap Pajak 12 bulan',
      'Rekap Bagi Hasil 12 bulan',
      'Laba Rugi tahunan',
      'Neraca tahunan'
    ),
    'months', v_months,
    'tax_pades', v_tax_pades,
    'annual_income_statement', v_annual_income,
    'annual_balance_sheet', v_annual_balance
  );
end;
$$;

grant execute on function public.get_lpj_bundle(integer) to authenticated;