const http = require('http');
const PORT = process.env.PORT || 8765;

function post(method, params, token) {
  return new Promise((res, rej) => {
    const body = JSON.stringify({ method, params, token });
    const req = http.request({ host: '127.0.0.1', port: PORT, path: '/api', method: 'POST', headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) } }, r => {
      let d = ''; r.on('data', c => d += c); r.on('end', () => { try { res({ status: r.statusCode, body: JSON.parse(d) }); } catch (e) { res({ status: r.statusCode, body: d }); } });
    });
    req.on('error', rej); req.write(body); req.end();
  });
}

(async () => {
  const login = await post('login', { username: 'admin', password: 'admin123' });
  if (!login.body.ok) { console.log('LOGIN FAILED', JSON.stringify(login.body).slice(0, 300)); process.exit(1); }
  const token = login.body.data.token;
  let fails = 0;
  const check = async (name, method, params) => {
    const r = await post(method, params || {}, token);
    const ok = r.body && r.body.ok;
    if (!ok) fails++;
    console.log((ok ? '✅' : '❌'), name, ok ? '' : JSON.stringify(r.body).slice(0, 260));
    return r.body.data;
  };
  for (const m of ['dashboard', 'pos_products', 'customers', 'pln_customers', 'units', 'categories', 'cash_accounts', 'receivables', 'deposits', 'payables', 'restocks', 'stock_alerts', 'employees', 'payrolls', 'closings', 'notifications', 'audit_log', 'list_exports'])
    await check(m, m);
  await check('invoice_build', 'invoice_build', { customer_id: 1, period: '2026-12' });
  await check('expenses', 'expenses', { date_from: '2026-01-01', date_to: '2026-12-11' });
  await check('trial_balance', 'trial_balance', { date_from: '2026-01-01', date_to: '2026-12-11' });
  await check('ledger', 'ledger', { account_code: '1-100', date_from: '2026-01-01', date_to: '2026-12-11' });
  await check('income_statement', 'income_statement', { date_from: '2026-01-01', date_to: '2026-12-11' });
  await check('balance_sheet', 'balance_sheet', { date_to: '2026-12-11' });
  await check('equity_statement', 'equity_statement', { date_from: '2026-01-01', date_to: '2026-12-11' });
  await check('cash_flow', 'cash_flow', { date_from: '2026-01-01', date_to: '2026-12-11' });
  await check('year_summary', 'year_summary', { year: 2026 });
  await check('month_summary', 'month_summary', { period: '2026-12' });
  await check('income_by_unit', 'income_by_unit', { date_from: '2026-01-01', date_to: '2026-12-11' });
  await check('sale_get', 'sale_get', { id: 5 });
  await check('sales', 'sales', { limit: 5 });

  const sale = await post('sale_create', { sale: { items: [{ kind: 'catalog', product_id: 1, qty: 2 }, { kind: 'banner', meta: { length: 200, width: 100, unit: 'cm', design: true, mata_ayam: 4 } }], payment: 'tunai', paid: 200000 } }, token);
  if (!sale.body.ok) fails++;
  console.log((sale.body.ok ? '✅' : '❌'), 'sale_create', sale.body.ok ? sale.body.data.sale.number + ' total=' + sale.body.data.sale.total : JSON.stringify(sale.body).slice(0, 300));

  for (const kind of ['jurnal', 'neraca_saldo', 'laba_rugi', 'neraca', 'arus_kas', 'buku_besar', 'ekuitas', 'rekap_penjualan', 'pajak']) {
    for (const format of ['pdf', 'xlsx']) {
      if (['ekuitas', 'pajak', 'rekap_penjualan'].includes(kind) && format === 'xlsx') continue;
      const r = await post('report_export', { kind, format, date_from: '2026-01-01', date_to: '2026-12-11', year: 2026 }, token);
      if (!r.body.ok) fails++;
      console.log((r.body.ok ? '✅' : '❌'), 'export', kind, format, r.body.ok ? r.body.data.name : JSON.stringify(r.body.error).slice(0, 200));
    }
  }
  const inv = await post('invoices', {}, token);
  if (inv.body.data.invoices.length) {
    const pdf = await post('invoice_pdf', { id: inv.body.data.invoices[0].id }, token);
    if (!pdf.body.ok) fails++;
    console.log((pdf.body.ok ? '✅' : '❌'), 'invoice_pdf', pdf.body.ok ? pdf.body.data.name : pdf.body.error);
  }
  const pay = await post('payrolls', {}, token);
  if (pay.body.data.payrolls.length) {
    const sp = await post('payroll_pdf', { id: pay.body.data.payrolls[0].id }, token);
    if (!sp.body.ok) fails++;
    console.log((sp.body.ok ? '✅' : '❌'), 'payroll_pdf', sp.body.ok ? sp.body.data.name : sp.body.error);
  }
  const px = await post('product_export_xlsx', {}, token);
  if (!px.body.ok) fails++;
  console.log((px.body.ok ? '✅' : '❌'), 'product_export_xlsx');
  const rx = await post('sale_receipt', { id: sale.body.data.sale.id }, token);
  if (!rx.body.ok) fails++;
  console.log((rx.body.ok ? '✅' : '❌'), 'sale_receipt');
  console.log('\nTOTAL FAILURES:', fails);
  process.exit(fails ? 1 : 0);
})();
