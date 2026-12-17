import { PGlite } from "@electric-sql/pglite";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const migrationDir = path.join(root, "supabase", "migrations");
const migrations = [
  "20261217000100_p1_foundation.sql",
  "20261217000200_p1_rls.sql",
  "20261217000300_p2_auth_devices.sql",
  "20261217000400_p3_hot_exit.sql",
  "20261217000500_p4_onboarding_coa.sql",
  "20261217000600_p5_journal_engine.sql",
  "20261217000700_p6_pos_hold.sql",
  "20261217000800_p7_sale_payment.sql",
  "20261217000900_p8_print_logs.sql",
  "20261217001000_p9_cash_gopay.sql",
  "20261217001100_p10_inventory_opname.sql",
  "20261217001200_p11_receivables_installments.sql",
  "20261217001300_p12_reports_drive.sql",
  "20261217001400_p13_closing.sql",
  "20261217001500_p14_tax_pades.sql",
  "20261217001600_p14_lpj.sql",
  "20261217001700_p15_assets_payroll.sql",
  "20261217001800_p16_rotation.sql",
  "20261217001900_p17_cleaner.sql",
  "20261217002000_p18_notifications.sql",
  "20261217002100_p20_hardening.sql",
  "20261217002200_p21_mfa_otp.sql"
];

const ids = {
  user: "10000000-0000-4000-8000-000000000001",
  otherUser: "10000000-0000-4000-8000-000000000002",
  store: "20000000-0000-4000-8000-000000000001",
  otherStore: "20000000-0000-4000-8000-000000000002",
  device: "30000000-0000-4000-8000-000000000001",
  secondDevice: "30000000-0000-4000-8000-000000000002",
  thirdDevice: "30000000-0000-4000-8000-000000000003",
  otherDevice: "30000000-0000-4000-8000-000000000004",
  unknownDevice: "30000000-0000-4000-8000-000000000099",
  session: "70000000-0000-4000-8000-000000000001",
  otherSession: "70000000-0000-4000-8000-000000000002",
  product: "40000000-0000-4000-8000-000000000001",
  otherProduct: "40000000-0000-4000-8000-000000000002",
  draft: "50000000-0000-4000-8000-000000000001"
};

function sqlLiteral(value) {
  return `'${String(value).replaceAll("'", "''")}'`;
}

async function setIdentity(db, userId, deviceId, sessionId = ids.session) {
  await db.query("select set_config('request.jwt.claim.sub', $1, false)", [userId]);
  await db.query(
    "select set_config('request.jwt.claim.session_id', $1, false)",
    [sessionId]
  );
  await db.query(
    "select set_config('request.jwt.claims', $1, false)",
    [JSON.stringify({ sub: userId, session_id: sessionId, role: "authenticated" })]
  );
  await db.query("select set_config('request.headers', $1, false)", [
    JSON.stringify({ "x-device-id": deviceId })
  ]);
}

async function asAuthenticated(db, userId, deviceId, sessionId = ids.session) {
  await db.exec("reset role");
  await setIdentity(db, userId, deviceId, sessionId);
  await db.exec("set role authenticated");
}

async function trustDeviceForTest(db, deviceId, sessionId = ids.session) {
  await db.exec("reset role");
  await db.query(
    `update public.devices
     set mfa_verified_at = now(), trusted_at = now(),
         mfa_session_id = $2, revoked_at = null
     where id = $1`,
    [deviceId, sessionId]
  );
}

async function asServiceRole(db) {
  await db.exec("reset role");
  await db.exec("set role service_role");
}

const prelude = `
create role anon nologin;
create role authenticated nologin;
create role service_role nologin bypassrls;
create schema if not exists auth;
create table if not exists auth.users (
  id uuid primary key,
  email text
);
create or replace function auth.uid()
returns uuid
language sql
stable
as $$
  select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid;
$$;
grant usage on schema public to anon, authenticated;
grant usage on schema auth to anon, authenticated;
grant execute on function auth.uid() to anon, authenticated;
`;

const db = new PGlite();

try {
  await db.exec(prelude);
  for (const migration of migrations) {
    const sql = await readFile(path.join(migrationDir, migration), "utf8");
    await db.exec(sql);
    console.log(`migration OK: ${migration}`);
  }

  const expectedTables = [
    "stores", "users", "profiles", "devices", "workspace_state", "drafts",
    "coa_accounts", "periods", "journals", "journal_lines", "year_summaries",
    "products", "product_units", "purchases", "purchase_items", "stock_moves",
    "opnames", "sales", "sale_items", "sale_payments", "returns", "receivables",
    "installments", "cash_transactions", "gopay_reconciliations", "assets",
    "depreciation_entries", "employees", "payrolls", "tax_months",
    "pades_months", "drive_files", "rotation_runs", "closing_runs",
    "notifications", "text_templates", "audit_log", "auth_login_guards",
    "auth_otp_challenges"
  ];
  const tableResult = await db.query(
    "select tablename from pg_tables where schemaname = 'public'"
  );
  const actualTables = new Set(tableResult.rows.map((row) => row.tablename));
  for (const table of expectedTables) {
    assert.ok(actualTables.has(table), `tabel wajib tidak ada: ${table}`);
  }

  const rlsResult = await db.query(
    "select tablename, rowsecurity from pg_tables where schemaname = 'public'"
  );
  for (const row of rlsResult.rows) {
    assert.equal(row.rowsecurity, true, `RLS belum aktif pada ${row.tablename}`);
  }

  await db.query("insert into auth.users(id, email) values ($1, 'kasir@example.test'), ($2, 'lain@example.test')", [
    ids.user,
    ids.otherUser
  ]);

  await asAuthenticated(db, ids.user, ids.device);
  const firstBootstrap = await db.query(
    "select public.bootstrap_store('BUMDes Banyu Bening', 'Kasir Utama', 'kasir@example.test') as result"
  );
  assert.equal(firstBootstrap.rows[0].result.status, "CREATED");
  const storeId = firstBootstrap.rows[0].result.store_id;

  await asAuthenticated(db, ids.otherUser, ids.otherDevice);
  const otherBootstrap = await db.query(
    "select public.bootstrap_store('Toko Lain', 'Kasir Lain', 'lain@example.test') as result"
  );
  assert.equal(otherBootstrap.rows[0].result.status, "CREATED");
  const otherStoreId = otherBootstrap.rows[0].result.store_id;

  await db.exec("reset role");
  await db.query(
    `insert into public.devices(
       id, store_id, computer_name, mfa_verified_at, trusted_at, mfa_session_id
     ) values
       ($1, $2, 'KASIR-PC', now(), now(), $5),
       ($3, $4, 'PC-LAIN', now(), now(), $5)`,
    [ids.device, storeId, ids.otherDevice, otherStoreId, ids.session]
  );

  await asAuthenticated(db, ids.user, ids.device);
  await db.query(
    "insert into public.products(id, store_id, code, name, category, sale_price) values ($1, $2, 'ATK-001', 'Pensil 2B', 'ATK', 3000)",
    [ids.product, storeId]
  );
  const ownProduct = await db.query("select code, name from public.products where id = $1", [ids.product]);
  assert.equal(ownProduct.rows.length, 1);
  assert.equal(ownProduct.rows[0].code, "ATK-001");

  await asAuthenticated(db, ids.user, ids.unknownDevice);
  await assert.rejects(
    db.query(
      "insert into public.products(id, store_id, code, name) values ($1, $2, 'ATK-002', 'Produk Ilegal')",
      ["40000000-0000-4000-8000-000000000003", storeId]
    ),
    /row-level security|permission denied/i,
    "device tak terdaftar harus ditolak RLS"
  );
  const unknownDeviceRead = await db.query("select id from public.products");
  assert.equal(unknownDeviceRead.rows.length, 0, "device tak terdaftar tidak boleh membaca data");

  await db.exec("reset role");
  await db.query(
    "insert into public.products(id, store_id, code, name) values ($1, $2, 'LAIN-001', 'Produk Toko Lain')",
    [ids.otherProduct, otherStoreId]
  );
  await asAuthenticated(db, ids.user, ids.device);
  const crossTenantRead = await db.query("select id from public.products where id = $1", [ids.otherProduct]);
  assert.equal(crossTenantRead.rows.length, 0, "data toko lain tidak boleh terbaca");

  await db.exec("reset role");
  await db.query("update public.devices set revoked_at = now() where id = $1", [ids.device]);
  await asAuthenticated(db, ids.user, ids.device);
  const revokedRead = await db.query("select id from public.products");
  assert.equal(revokedRead.rows.length, 0, "device tercabut harus kehilangan akses seketika");

  await db.exec("reset role");
  await db.exec("set role anon");
  await assert.rejects(db.query("select * from public.products"), /permission denied/i);
  await db.exec("reset role");

  // P2: perangkat pertama diaktifkan kembali, lalu tiga slot diisi atomik.
  await asAuthenticated(db, ids.user, ids.device);
  let firstRegistration = await db.query(
    "select public.register_device($1, 'KASIR-PC', 'Kasir utama') as result",
    [ids.device]
  );
  assert.equal(firstRegistration.rows[0].result.status, "OTP_REQUIRED");
  const pendingRead = await db.query("select id from public.products");
  assert.equal(pendingRead.rows.length, 0, "sesi Pending Verification tidak boleh membaca data kasir");
  await assert.rejects(
    db.query(
      "insert into public.products(id, store_id, code, name) values ($1, $2, 'PENDING-001', 'Tidak Boleh')",
      ["40000000-0000-4000-8000-000000000099", storeId]
    ),
    /row-level security|permission denied/i,
    "sesi Pending Verification tidak boleh menulis data kasir"
  );
  await trustDeviceForTest(db, ids.device);
  await asAuthenticated(db, ids.user, ids.device);
  firstRegistration = await db.query(
    "select public.register_device($1, 'KASIR-PC', 'Kasir utama') as result",
    [ids.device]
  );
  assert.equal(firstRegistration.rows[0].result.status, "OK");

  for (const [deviceId, name] of [
    [ids.secondDevice, "LAPTOP-KASIR"],
    [ids.thirdDevice, "TABLET-KASIR"]
  ]) {
    let registration = await db.query(
      "select public.register_device($1, $2, '') as result",
      [deviceId, name]
    );
    assert.equal(registration.rows[0].result.status, "OTP_REQUIRED");
    await trustDeviceForTest(db, deviceId);
    await asAuthenticated(db, ids.user, ids.device);
    registration = await db.query(
      "select public.register_device($1, $2, '') as result",
      [deviceId, name]
    );
    assert.equal(registration.rows[0].result.status, "OK");
  }

  const fourth = await db.query(
    "select public.register_device($1, 'PC-KEEMPAT', '') as result",
    [ids.unknownDevice]
  );
  assert.equal(fourth.rows[0].result.status, "DEVICE_LIMIT");
  assert.equal(fourth.rows[0].result.devices.length, 3);

  // RPC Kelola Perangkat tetap dapat dipanggil dari perangkat ke-4 yang belum terdaftar.
  await asAuthenticated(db, ids.user, ids.unknownDevice);
  const managed = await db.query("select public.list_my_devices() as result");
  assert.equal(managed.rows[0].result.status, "OK");
  assert.equal(managed.rows[0].result.devices.length, 3);

  const revoked = await db.query("select public.revoke_my_device($1) as result", [ids.secondDevice]);
  assert.equal(revoked.rows[0].result.status, "REVOKED");
  assert.equal(revoked.rows[0].result.devices.length, 2);

  let replacement = await db.query(
    "select public.register_device($1, 'PC-PENGGANTI', '') as result",
    [ids.unknownDevice]
  );
  assert.equal(replacement.rows[0].result.status, "OTP_REQUIRED");
  await trustDeviceForTest(db, ids.unknownDevice);
  await asAuthenticated(db, ids.user, ids.device);
  replacement = await db.query(
    "select public.register_device($1, 'PC-PENGGANTI', '') as result",
    [ids.unknownDevice]
  );
  assert.equal(replacement.rows[0].result.status, "OK");
  await asAuthenticated(db, ids.user, ids.unknownDevice);
  const touched = await db.query("select public.touch_my_device() as result");
  assert.equal(touched.rows[0].result.status, "OK");

  await db.query("select public.revoke_my_device($1) as result", [ids.unknownDevice]);
  const revokedReplacementRead = await db.query("select id from public.products");
  assert.equal(revokedReplacementRead.rows.length, 0, "sesi perangkat tercabut invalid real-time");

  // P2: jeda login bertahap dan reset setelah autentikasi berhasil.
  await db.exec("reset role");
  await db.exec("set role anon");
  for (let attempt = 0; attempt < 3; attempt += 1) {
    await db.query("select public.record_login_failure('kasir@example.test') as result");
  }
  const throttled = await db.query("select public.check_login_allowed('kasir@example.test') as result");
  assert.equal(throttled.rows[0].result.allowed, false);
  assert.ok(throttled.rows[0].result.retry_after_seconds > 0);

  await asAuthenticated(db, ids.user, ids.device);
  const success = await db.query("select public.record_login_success('kasir@example.test') as result");
  assert.equal(success.rows[0].result.status, "OK");
  const resetGuard = await db.query("select public.check_login_allowed('kasir@example.test') as result");
  assert.equal(resetGuard.rows[0].result.allowed, true);

  // P3: autosave server, version counter, konflik, workspace, dan hapus setelah posting.
  const firstDraft = await db.query(
    `select public.save_draft($1, 'SALE', 'Transaksi kasir', '{"items":[],"qty":0}'::jsonb, 0, 1) as result`,
    [ids.draft]
  );
  assert.equal(firstDraft.rows[0].result.status, "OK");
  assert.equal(firstDraft.rows[0].result.draft.version, 1);

  const secondDraft = await db.query(
    `select public.save_draft($1, 'SALE', 'Transaksi kasir', '{"items":[{"qty":2}],"qty":2}'::jsonb, 1, 2) as result`,
    [ids.draft]
  );
  assert.equal(secondDraft.rows[0].result.status, "OK");
  assert.equal(secondDraft.rows[0].result.draft.version, 2);

  const conflict = await db.query(
    `select public.save_draft($1, 'SALE', 'Timpa diam-diam', '{"items":[],"qty":99}'::jsonb, 1, 3) as result`,
    [ids.draft]
  );
  assert.equal(conflict.rows[0].result.status, "CONFLICT");
  assert.equal(conflict.rows[0].result.draft.version, 2);
  assert.equal(conflict.rows[0].result.draft.payload.qty, 2);

  const workspace = await db.query(
    `select public.save_workspace_state('pos', $1, '[{"id":"pos"}]'::jsonb, '{"field":"qty"}'::jsonb, '{"start":2}'::jsonb) as result`,
    [ids.draft]
  );
  assert.equal(workspace.rows[0].result.status, "OK");

  const earlyDelete = await db.query("select public.delete_draft_after_post($1) as result", [ids.draft]);
  assert.equal(earlyDelete.rows[0].result.status, "POST_REQUIRED");

  await db.exec("reset role");
  await db.query("select app.finalize_draft($1, 'TRX-TEST-001')", [ids.draft]);
  await asAuthenticated(db, ids.user, ids.device);
  const deleted = await db.query("select public.delete_draft_after_post($1) as result", [ids.draft]);
  assert.equal(deleted.rows[0].result.status, "OK");

  // P4: COA default terpasang otomatis dan saldo awal membentuk jurnal balance.
  const coa = await db.query(
    "select code, account_type, normal_balance from public.coa_accounts where store_id = $1 order by code",
    [storeId]
  );
  assert.ok(coa.rows.length >= 40);
  const cashAccount = coa.rows.find((row) => row.code === "1-100");
  const modalAccount = coa.rows.find((row) => row.code === "3-101");
  assert.equal(cashAccount.account_type, "ASSET");
  assert.equal(cashAccount.normal_balance, "DEBIT");
  assert.equal(modalAccount.account_type, "EQUITY");
  assert.equal(modalAccount.normal_balance, "CREDIT");

  const openingItems = [
    {
      account_code: "1-100",
      subledger_type: "CASH",
      import_key: "opening-cash-2026",
      debit: 1000000,
      description: "Kas awal"
    },
    {
      account_code: "1-200",
      subledger_type: "INVENTORY",
      import_key: "opening-stock-2026",
      debit: 10000,
      description: "Persediaan awal",
      metadata: { product_id: ids.product, quantity: 10, unit_cost: 1000 }
    },
    {
      account_code: "1-110",
      subledger_type: "RECEIVABLE",
      import_key: "opening-receivable-2026",
      debit: 500000,
      description: "Piutang Pemdes",
      metadata: {
        invoice_no: "INV-PEMDES-001",
        customer_name: "Pemdes Banyu Bening",
        due_date: "2027-01-17"
      }
    }
  ];
  const opening = await db.query(
    "select public.create_opening_balance_batch($1::jsonb, 'OPEN-TEST-001') as result",
    [JSON.stringify(openingItems)]
  );
  assert.equal(opening.rows[0].result.status, "DRAFT");
  const batchId = opening.rows[0].result.batch_id;

  const posted = await db.query(
    "select public.post_opening_balance_batch($1, '2026-12-17') as result",
    [batchId]
  );
  assert.equal(posted.rows[0].result.status, "POSTED");
  assert.equal(Number(posted.rows[0].result.modal_credit), 1510000);
  const journalLines = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [posted.rows[0].result.journal_id]
  );
  assert.equal(Number(journalLines.rows[0].debit), Number(journalLines.rows[0].credit));
  assert.equal(Number(journalLines.rows[0].debit), 1510000);

  const openingStock = await db.query(
    "select quantity_delta from public.stock_moves where reference_id = $1 and move_type = 'OPENING'",
    [batchId]
  );
  assert.equal(Number(openingStock.rows[0].quantity_delta), 10);
  const openingReceivable = await db.query(
    "select principal from public.receivables where invoice_no = 'INV-PEMDES-001'"
  );
  assert.equal(Number(openingReceivable.rows[0].principal), 500000);

  const secondPost = await db.query(
    "select public.post_opening_balance_batch($1, '2026-12-17') as result",
    [batchId]
  );
  assert.equal(secondPost.rows[0].result.status, "ALREADY_POSTED");
  await assert.rejects(
    db.query(
      "select public.create_opening_balance_batch($1::jsonb, 'OPEN-TEST-DUPLIKAT') as result",
      [JSON.stringify(openingItems)]
    ),
    /DUPLICATE_IMPORT_KEY|duplicate key/i
  );
  const onboarding = await db.query("select public.get_onboarding_status() as result");
  assert.equal(onboarding.rows[0].result.coa_ready, true);
  assert.equal(onboarding.rows[0].result.opening_balance_posted, true);
  assert.equal(onboarding.rows[0].result.ready, true);

  // P5: jurnal umum manual, balance, idempotensi sumber, akun tambahan, reversal.
  const addedAccount = await db.query(
    "select public.add_coa_account('5-312', 'Beban Parkir', 'EXPENSE', 'DEBIT') as result"
  );
  assert.equal(addedAccount.rows[0].result.status, "OK");
  const manualJournal = await db.query(
    "select public.post_journal_entry($1::jsonb, 'MANUAL', null, 'Jurnal umum uji', '2026-12-17') as result",
    [JSON.stringify([
      { account_code: "5-312", debit: 25000, description: "Parkir" },
      { account_code: "1-100", credit: 25000, description: "Kas" }
    ])]
  );
  assert.equal(manualJournal.rows[0].result.status, "OK");
  const manualJournalId = manualJournal.rows[0].result.journal_id;
  await assert.rejects(
    db.query(
      "select public.post_journal_entry($1::jsonb, 'MANUAL_BAD', null, 'Tidak balance', '2026-12-17') as result",
      [JSON.stringify([
        { account_code: "5-312", debit: 1000 },
        { account_code: "1-100", credit: 900 }
      ])]
    ),
    /tidak balance/i
  );
  const reversal = await db.query(
    "select public.reverse_journal($1, 'Koreksi salah akun', '2026-12-17') as result",
    [manualJournalId]
  );
  assert.equal(reversal.rows[0].result.status, "OK");
  const reversedLines = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [reversal.rows[0].result.journal_id]
  );
  assert.equal(Number(reversedLines.rows[0].debit), 25000);
  assert.equal(Number(reversedLines.rows[0].credit), 25000);

  // P6: hold/keranjang sementara tidak membuat jurnal atau stok.
  const held = await db.query(
    "select public.create_held_cart('Pelanggan A', $1::jsonb) as result",
    [JSON.stringify({ items: [{ product_id: ids.product, quantity: 2 }] })]
  );
  assert.equal(held.rows[0].result.status, "OK");
  const holdId = held.rows[0].result.id;
  const heldRow = await db.query("select hold_no, label from public.held_carts where id = $1", [holdId]);
  assert.match(heldRow.rows[0].hold_no, /^HOLD-/);
  const deletedHold = await db.query("select public.delete_held_cart($1) as result", [holdId]);
  assert.equal(deletedHold.rows[0].result.status, "OK");

  // P7: diskon, lunas+kembali, HPP, stok, dan jurnal seimbang.
  const approval = await db.query(
    "select public.set_approval_password('Rahasia123', null) as result"
  );
  assert.equal(approval.rows[0].result.status, "OK");
  const saleId = "60000000-0000-4000-8000-000000000001";
  const salePayload = {
    sale_id: saleId,
    sold_at: "2026-12-17T10:00:00+07:00",
    customer_name: "Pelanggan Tunai",
    items: [{
      product_id: ids.product,
      quantity: 2,
      discount: { type: "PERCENT", value: 10, reason: "Promo manual" }
    }],
    discount: { type: "NOMINAL", value: 400, reason: "Potongan transaksi" },
    payments: [{ method: "TUNAI", account_code: "1-100", amount: 10000 }]
  };
  const sale = await db.query("select public.complete_sale($1::jsonb) as result", [JSON.stringify(salePayload)]);
  assert.equal(sale.rows[0].result.status, "OK");
  assert.equal(Number(sale.rows[0].result.subtotal), 6000);
  assert.equal(Number(sale.rows[0].result.discount_total), 1000);
  assert.equal(Number(sale.rows[0].result.total), 5000);
  assert.equal(Number(sale.rows[0].result.paid_amount), 10000);
  assert.equal(Number(sale.rows[0].result.change_amount), 5000);
  assert.equal(Number(sale.rows[0].result.hpp_total), 2000);
  const saleJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [sale.rows[0].result.journal_id]
  );
  assert.equal(Number(saleJournal.rows[0].debit), Number(saleJournal.rows[0].credit));
  assert.equal(Number(saleJournal.rows[0].debit), 7000);
  const revenueLine = await db.query(
    "select line.credit from public.journal_lines line join public.coa_accounts account on account.id = line.account_id where line.journal_id = $1 and account.code = '4-101'",
    [sale.rows[0].result.journal_id]
  );
  assert.equal(Number(revenueLine.rows[0].credit), 5000);
  const stockAfterSale = await db.query(
    "select app.current_stock($1, $2) as quantity", [storeId, ids.product]
  );
  assert.equal(Number(stockAfterSale.rows[0].quantity), 8);
  const saleRetry = await db.query("select public.complete_sale($1::jsonb) as result", [JSON.stringify(salePayload)]);
  assert.equal(saleRetry.rows[0].result.idempotent, true);
  assert.equal(saleRetry.rows[0].result.sale_id, saleId);

  // P7: bon/sebagian membentuk piutang, bukan double count pendapatan.
  const creditSaleId = "60000000-0000-4000-8000-000000000002";
  const creditSale = await db.query(
    "select public.complete_sale($1::jsonb) as result",
    [JSON.stringify({
      sale_id: creditSaleId,
      sold_at: "2026-12-17T11:00:00+07:00",
      customer_name: "Pemdes Banyu Bening",
      due_date: "2027-01-17",
      items: [{ product_id: ids.product, quantity: 1 }],
      payments: [{ method: "TUNAI", amount: 1000 }]
    })]
  );
  assert.equal(creditSale.rows[0].result.payment_status, "SEBAGIAN");
  assert.equal(Number(creditSale.rows[0].result.paid_amount), 1000);
  assert.equal(Number(creditSale.rows[0].result.receivable_amount), 2000);
  const receivable = await db.query(
    "select principal, status from public.receivables where sale_id = $1", [creditSaleId]
  );
  assert.equal(Number(receivable.rows[0].principal), 2000);
  assert.equal(receivable.rows[0].status, "OPEN");

  await assert.rejects(
    db.query(
      "select public.complete_sale($1::jsonb) as result",
      [JSON.stringify({
        sold_at: "2026-12-17T11:30:00+07:00",
        items: [{ product_id: ids.product, quantity: 99 }]
      })]
    ),
    /Stok .* tidak cukup/
  );

  // P7: void adalah reversal, bukan edit/hapus transaksi.
  const voided = await db.query(
    "select public.void_sale($1, 'Pelanggan membatalkan', 'Rahasia123', '2026-12-17') as result",
    [saleId]
  );
  assert.equal(voided.rows[0].result.status, "OK");
  const voidedSale = await db.query("select status, void_reason from public.sales where id = $1", [saleId]);
  assert.equal(voidedSale.rows[0].status, "VOID");
  const stockAfterVoid = await db.query(
    "select app.current_stock($1, $2) as quantity", [storeId, ids.product]
  );
  assert.equal(Number(stockAfterVoid.rows[0].quantity), 9);
  const auditRow = await db.query(
    "select action, previous_hash, entry_hash from public.audit_log where entity_id = $1 order by occurred_at desc limit 1",
    [saleId]
  );
  assert.equal(auditRow.rows[0].action, "SALE_VOID");
  assert.ok(auditRow.rows[0].entry_hash.length === 64);

  console.log("RLS OK: bootstrap, device aktif, device asing, isolasi tenant, revoke, dan anon");
  console.log("P2 OK: batas atomik 3 perangkat, Kelola Perangkat, revoke real-time, jeda login");
  console.log("P3 OK: draf version anti-overwrite, workspace, hapus setelah posting");
  console.log("P4 OK: COA default, saldo awal subledger, jurnal balance, anti duplikasi impor");
  console.log("P5 OK: jurnal balance, idempotensi sumber, COA tambah, reversal");
  console.log("P6 OK: hold/recall server tanpa transaksi resmi");
  // P8: log cetak/DUPLIKAT tersimpan per toko dan perangkat.
  const printLog = await db.query(
    "select public.record_print_event('PENJUALAN', $1, true, 'Thermal 58mm', 'PRINTED', null) as result",
    [sale.rows[0].result.sale_no]
  );
  assert.equal(printLog.rows[0].result.status, "OK");
  const printRow = await db.query(
    "select duplicate, status, device_id from public.print_logs where id = $1",
    [printLog.rows[0].result.id]
  );
  assert.equal(printRow.rows[0].duplicate, true);
  assert.equal(printRow.rows[0].status, "PRINTED");
  assert.equal(printRow.rows[0].device_id, ids.device);

  console.log("P7 OK: diskon teraudit, lunas/sebagian/hutang, kembalian, HPP, void reversal");
  // P9: beban manual, penerimaan lain, top-up GoPay, dan rekonsiliasi.
  const expenseRequestId = "70000000-0000-4000-8000-000000000001";
  const expense = await db.query(
    "select public.record_cash_transaction('EXPENSE', 25000, '1-100', '5-303', 'Konsumsi', 'Konsumsi rapat', '2026-12-17T12:00:00+07:00', 'Rapat pengurus', null, $1) as result",
    [expenseRequestId]
  );
  assert.equal(expense.rows[0].result.status, "OK");
  assert.equal(expense.rows[0].result.debit_account, "5-303");
  assert.equal(expense.rows[0].result.credit_account, "1-100");
  const expenseRetry = await db.query(
    "select public.record_cash_transaction('EXPENSE', 25000, '1-100', '5-303', 'Konsumsi', 'Konsumsi rapat', '2026-12-17T12:00:00+07:00', 'Rapat pengurus', null, $1) as result",
    [expenseRequestId]
  );
  assert.equal(expenseRetry.rows[0].result.idempotent, true);
  const expenseJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [expense.rows[0].result.journal_id]
  );
  assert.equal(Number(expenseJournal.rows[0].debit), 25000);
  assert.equal(Number(expenseJournal.rows[0].credit), 25000);

  const otherIncome = await db.query(
    "select public.record_cash_transaction('OTHER_INCOME', 50000, '1-100', '4-900', 'Hibah', 'Hibah warga', '2026-12-17T12:15:00+07:00', null, null, '70000000-0000-4000-8000-000000000002') as result"
  );
  assert.equal(otherIncome.rows[0].result.debit_account, "1-100");
  assert.equal(otherIncome.rows[0].result.credit_account, "4-900");

  const gopayTopup = await db.query(
    "select public.record_gopay_topup(100000, 1500, '1-100', '2026-12-17T13:00:00+07:00', 'Admin manual', '70000000-0000-4000-8000-000000000003') as result"
  );
  assert.equal(gopayTopup.rows[0].result.status, "OK");
  const gopayTopupJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [gopayTopup.rows[0].result.journal_id]
  );
  assert.equal(Number(gopayTopupJournal.rows[0].debit), 101500);
  assert.equal(Number(gopayTopupJournal.rows[0].credit), 101500);
  const gopayBalance = await db.query(
    "select public.get_account_balance('1-101', '2026-12-17') as result"
  );
  assert.equal(Number(gopayBalance.rows[0].result.balance), 100000);

  const reconciliation = await db.query(
    "select public.record_gopay_reconciliation('2026-12-01', '2026-12-17', $1, 'Selisih mutasi manual', '70000000-0000-4000-8000-000000000004') as result",
    [Number(gopayBalance.rows[0].result.balance) + 500]
  );
  assert.equal(Number(reconciliation.rows[0].result.difference), 500);
  assert.ok(reconciliation.rows[0].result.journal_id);
  const reconJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [reconciliation.rows[0].result.journal_id]
  );
  assert.equal(Number(reconJournal.rows[0].debit), 500);
  assert.equal(Number(reconJournal.rows[0].credit), 500);

  console.log("P8 OK: log cetak DUPLIKAT per toko/perangkat");
  // P10: restok moving-average HPP dan opname stock.
  const purchaseId = "80000000-0000-4000-8000-000000000001";
  const purchase = await db.query(
    "select public.record_purchase($1::jsonb) as result",
    [JSON.stringify({
      purchase_id: purchaseId,
      purchased_at: "2026-12-17T14:00:00+07:00",
      payment_account_code: "1-100",
      items: [{ product_id: ids.product, quantity: 5, unit_cost: 2000 }]
    })]
  );
  assert.equal(purchase.rows[0].result.status, "OK");
  assert.equal(Number(purchase.rows[0].result.total), 10000);
  const purchaseJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [purchase.rows[0].result.journal_id]
  );
  assert.equal(Number(purchaseJournal.rows[0].debit), 10000);
  assert.equal(Number(purchaseJournal.rows[0].credit), 10000);
  const stockAfterPurchase = await db.query(
    "select app.current_stock($1, $2) as quantity, moving_average_cost from public.products where id = $2",
    [storeId, ids.product]
  );
  assert.equal(Number(stockAfterPurchase.rows[0].quantity), 14);
  assert.equal(Number(stockAfterPurchase.rows[0].moving_average_cost), 1357.142857);
  const purchaseRetry = await db.query(
    "select public.record_purchase($1::jsonb) as result",
    [JSON.stringify({
      purchase_id: purchaseId,
      items: [{ product_id: ids.product, quantity: 5, unit_cost: 2000 }]
    })]
  );
  assert.equal(purchaseRetry.rows[0].result.idempotent, true);

  const opnameId = "80000000-0000-4000-8000-000000000002";
  const opname = await db.query(
    "select public.create_opname($1::jsonb) as result",
    [JSON.stringify({
      opname_id: opnameId,
      opname_date: "2026-12-17",
      opname_type: "DAILY",
      reason: "Selisih hitung harian",
      items: [{ product_id: ids.product, physical_quantity: 12, reason: "Dua hilang" }]
    })]
  );
  assert.equal(opname.rows[0].result.status, "OK");
  const opnamePosted = await db.query(
    "select public.post_opname($1) as result", [opnameId]
  );
  assert.equal(opnamePosted.rows[0].result.status, "OK");
  assert.ok(Number(opnamePosted.rows[0].result.negative) > 0);
  const opnameJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [opnamePosted.rows[0].result.journal_id]
  );
  assert.equal(Number(opnameJournal.rows[0].debit), Number(opnameJournal.rows[0].credit));
  const stockAfterOpname = await db.query(
    "select app.current_stock($1, $2) as quantity", [storeId, ids.product]
  );
  assert.equal(Number(stockAfterOpname.rows[0].quantity), 12);
  const stockLevels = await db.query("select public.get_stock_levels(false) as result");
  const level = stockLevels.rows[0].result.find((row) => row.product_id === ids.product);
  assert.equal(Number(level.quantity), 12);
  assert.equal(Number(level.valuation), 16285.71);

  console.log("P9 OK: beban manual, penerimaan lain, GoPay top-up/admin, rekonsiliasi");
  // P11: invoice Pemdes, cicilan, aging, dan kartu Lancar/Hutang/Total.
  const cardsBefore = await db.query(
    "select public.get_revenue_cards('2026-01-01', '2026-12-31') as result"
  );
  assert.equal(Number(cardsBefore.rows[0].result.lancar), 1000);
  assert.equal(Number(cardsBefore.rows[0].result.hutang), 502000);

  const pemdesInvoice = await db.query(
    "select public.create_pemdes_invoice('INV-PEMDES-002', 'Pemdes Banyu Bening', 300000, '2026-12-17', '2027-01-17', 'Tagihan air Desember', '90000000-0000-4000-8000-000000000001') as result"
  );
  assert.equal(pemdesInvoice.rows[0].result.status, "OK");
  const pemdesReceivableId = pemdesInvoice.rows[0].result.receivable_id;
  const installmentRequestId = "90000000-0000-4000-8000-000000000002";
  const installment = await db.query(
    "select public.record_installment($1, 100000, 'TUNAI', '1-100', '2026-12-17T15:00:00+07:00', null, 'Cicilan pertama', $2) as result",
    [pemdesReceivableId, installmentRequestId]
  );
  assert.equal(Number(installment.rows[0].result.outstanding), 200000);
  assert.equal(installment.rows[0].result.receivable_status, "OPEN");
  const installmentRetry = await db.query(
    "select public.record_installment($1, 100000, 'TUNAI', '1-100', '2026-12-17T15:00:00+07:00', null, 'Cicilan pertama', $2) as result",
    [pemdesReceivableId, installmentRequestId]
  );
  assert.equal(installmentRetry.rows[0].result.idempotent, true);
  const installmentJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [installment.rows[0].result.journal_id]
  );
  assert.equal(Number(installmentJournal.rows[0].debit), 100000);
  assert.equal(Number(installmentJournal.rows[0].credit), 100000);

  const saleReceivable = await db.query(
    "select id from public.receivables where sale_id = $1", [creditSaleId]
  );
  const saleInstallment = await db.query(
    "select public.record_installment($1, 2000, 'TUNAI', '1-100', '2026-12-17T15:30:00+07:00', null, 'Pelunasan bon', '90000000-0000-4000-8000-000000000003') as result",
    [saleReceivable.rows[0].id]
  );
  assert.equal(Number(saleInstallment.rows[0].result.outstanding), 0);
  assert.equal(saleInstallment.rows[0].result.receivable_status, "PAID");
  await assert.rejects(
    db.query(
      "select public.record_installment($1, 1, 'TUNAI', '1-100', '2026-12-17T15:40:00+07:00', null, 'Berlebih', '90000000-0000-4000-8000-000000000004') as result",
      [saleReceivable.rows[0].id]
    ),
    /Piutang terbuka tidak ditemukan/
  );

  const cardsAfter = await db.query(
    "select public.get_revenue_cards('2026-01-01', '2026-12-31') as result"
  );
  assert.equal(Number(cardsAfter.rows[0].result.lancar), 103000);
  assert.equal(Number(cardsAfter.rows[0].result.hutang), 700000);
  assert.equal(Number(cardsAfter.rows[0].result.total_tercatat), 803000);

  const aging = await db.query(
    "select public.get_receivables_overview('2027-02-17') as result"
  );
  const pemdesAging = aging.rows[0].result.items.find((row) => row.id === pemdesReceivableId);
  assert.equal(pemdesAging.aging_bucket, "31-60");
  assert.equal(Number(pemdesAging.outstanding), 200000);

  console.log("P10 OK: restok moving-average HPP, opname plus/minus, kartu stok");
  // P12: delapan laporan, jurnal/buku besar, dan metadata Drive.
  const trialBalance = await db.query(
    "select public.get_trial_balance('2026-01-01', '2026-12-31') as result"
  );
  assert.equal(trialBalance.rows[0].result.totals.balanced, true);
  assert.ok(trialBalance.rows[0].result.rows.length >= 42);
  const balanceSheet = await db.query(
    "select public.get_balance_sheet('2026-12-31') as result"
  );
  assert.equal(balanceSheet.rows[0].result.balanced, true);
  assert.equal(
    Number(balanceSheet.rows[0].result.total_assets),
    Number(balanceSheet.rows[0].result.total_liabilities_equity)
  );
  const income = await db.query(
    "select public.get_income_statement('2026-01-01', '2026-12-31') as result"
  );
  assert.equal(Number(income.rows[0].result.omzet), 3000);
  assert.ok(Number(income.rows[0].result.total_revenue) >= 303000);
  const cashFlow = await db.query(
    "select public.get_cash_flow('2026-01-01', '2026-12-31') as result"
  );
  assert.ok(Number.isFinite(Number(cashFlow.rows[0].result.closing_cash)));
  const equity = await db.query(
    "select public.get_equity_changes('2026-01-01', '2026-12-31') as result"
  );
  assert.ok(equity.rows[0].result.rows.length >= 1);
  const journalBook = await db.query(
    "select public.get_journal_book('2026-01-01', '2026-12-31', null) as result"
  );
  assert.ok(journalBook.rows[0].result.rows.length > 0);
  const ledger = await db.query(
    "select public.get_journal_book('2026-01-01', '2026-12-31', '1-100') as result"
  );
  assert.equal(ledger.rows[0].result.report_type, "LEDGER");
  assert.ok(ledger.rows[0].result.rows.every((row) => row.account_code === "1-100"));
  const monthlyRecap = await db.query(
    "select public.get_monthly_recap('2026-12-01', '2026-12-31') as result"
  );
  assert.ok(monthlyRecap.rows[0].result.rows.length >= 1);
  const coaReport = await db.query("select public.get_coa_report() as result");
  assert.ok(coaReport.rows[0].result.rows.length >= 42);
  const catalogReport = await db.query("select public.get_catalog_report() as result");
  assert.ok(catalogReport.rows[0].result.rows.some((row) => row.code === "ATK-001"));

  const driveMetadata = await db.query(
    "select public.register_drive_file('drive-file-report-2026', 2026, 'LAPORAN', 'Laporan-2026.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 2048, 'abc123', false, $1::jsonb, true) as result",
    [JSON.stringify({ report_types: ["TRIAL_BALANCE", "BALANCE_SHEET"] })]
  );
  assert.equal(driveMetadata.rows[0].result.status, "OK");
  const driveRow = await db.query(
    "select fiscal_year, category, verified_at is not null as verified from public.drive_files where id = $1",
    [driveMetadata.rows[0].result.id]
  );
  assert.equal(driveRow.rows[0].fiscal_year, 2026);
  assert.equal(driveRow.rows[0].category, "LAPORAN");
  assert.equal(driveRow.rows[0].verified, true);

  console.log("P11 OK: piutang tersatu, cicilan, aging, kartu Lancar/Hutang/Total");
  // P13: tutup bulan, lock, reopen, tutup tahun, dan grace.
  const novemberClose = await db.query(
    "select public.run_monthly_closing(2025, 11, true) as result"
  );
  assert.equal(novemberClose.rows[0].result.status, "OK");
  const novemberAgain = await db.query(
    "select public.run_monthly_closing(2025, 11, true) as result"
  );
  assert.equal(novemberAgain.rows[0].result.status, "ALREADY_CLOSED");
  await assert.rejects(
    db.query(
      "select public.post_journal_entry($1::jsonb, 'MANUAL', null, 'Setelah tutup', '2025-11-15') as result",
      [JSON.stringify([
        { account_code: "5-312", debit: 1000 },
        { account_code: "1-100", credit: 1000 }
      ])]
    ),
    /dikunci/
  );
  const novemberPeriod = await db.query(
    "select id from public.periods where store_id = $1 and period_type = 'MONTH' and year = 2025 and month = 11",
    [storeId]
  );
  const novemberReopen = await db.query(
    "select public.reopen_period($1, 'Koreksi setelah review', 'Rahasia123') as result",
    [novemberPeriod.rows[0].id]
  );
  assert.equal(novemberReopen.rows[0].result.status, "OK");
  const afterReopen = await db.query(
    "select public.post_journal_entry($1::jsonb, 'MANUAL_REOPEN', null, 'Koreksi susulan', '2025-11-15') as result",
    [JSON.stringify([
      { account_code: "5-312", debit: 1000 },
      { account_code: "1-100", credit: 1000 }
    ])]
  );
  assert.equal(afterReopen.rows[0].result.status, "OK");

  const manual2025 = await db.query(
    "select public.post_journal_entry($1::jsonb, 'MANUAL_2025', null, 'Pendapatan dan beban 2025', '2025-06-01') as result",
    [JSON.stringify([
      { account_code: "1-100", debit: 1000000 },
      { account_code: "4-101", credit: 1000000 },
      { account_code: "5-303", debit: 200000 },
      { account_code: "1-100", credit: 200000 }
    ])]
  );
  assert.equal(manual2025.rows[0].result.status, "OK");
  const yearlyClose = await db.query(
    "select public.run_yearly_closing(2025, true) as result"
  );
  assert.equal(yearlyClose.rows[0].result.status, "OK");
  assert.equal(Number(yearlyClose.rows[0].result.revenue), 1000000);
  assert.equal(Number(yearlyClose.rows[0].result.expense), 201000);
  assert.equal(Number(yearlyClose.rows[0].result.net_income), 799000);
  assert.ok(yearlyClose.rows[0].result.closing_journal_id);
  const closingJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [yearlyClose.rows[0].result.closing_journal_id]
  );
  assert.equal(Number(closingJournal.rows[0].debit), Number(closingJournal.rows[0].credit));
  const dashboard2025 = await db.query(
    "select public.get_closing_dashboard(2025) as result"
  );
  assert.equal(dashboard2025.rows[0].result.year_period.status, "CLOSED");
  assert.ok(dashboard2025.rows[0].result.months.every((month) => month.status === "CLOSED"));

  const yearPeriod = await db.query(
    "select id from public.periods where store_id = $1 and period_type = 'YEAR' and year = 2025",
    [storeId]
  );
  const yearReopen = await db.query(
    "select public.reopen_period($1, 'Audit tahunan', 'Rahasia123') as result",
    [yearPeriod.rows[0].id]
  );
  assert.equal(yearReopen.rows[0].result.status, "OK");
  assert.ok(yearReopen.rows[0].result.reversal_journal_id);
  const reversalLines = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [yearReopen.rows[0].result.reversal_journal_id]
  );
  assert.equal(Number(reversalLines.rows[0].debit), Number(reversalLines.rows[0].credit));
  const dashboardReopened = await db.query(
    "select public.get_closing_dashboard(2025) as result"
  );
  assert.equal(dashboardReopened.rows[0].result.year_period.status, "OPEN");
  assert.ok(dashboardReopened.rows[0].result.months.every((month) => month.status === "OPEN"));

  const grace = await db.query("select public.begin_year_end_grace(2026) as result");
  assert.equal(grace.rows[0].result.status, "GRACE");
  assert.ok(grace.rows[0].result.grace_until);

  console.log("P12 OK: Neraca, LR, Arus Kas, Ekuitas, Neraca Saldo, jurnal/besar, rekap, COA, katalog, Drive");
  // P14: pajak 0,5% dan bagi hasil tier sesuai contoh terverifikasi.
  const omzetJan = await db.query(
    "select public.post_journal_entry($1::jsonb, 'MANUAL_OMZET_JAN', null, 'Omzet Januari', '2026-01-31') as result",
    [JSON.stringify([
      { account_code: "1-100", debit: 1000000 },
      { account_code: "4-101", credit: 1000000 }
    ])]
  );
  assert.equal(omzetJan.rows[0].result.status, "OK");
  const taxJan = await db.query(
    "select public.calculate_monthly_tax(2026, 1) as result"
  );
  assert.equal(Number(taxJan.rows[0].result.omzet), 1000000);
  assert.equal(Number(taxJan.rows[0].result.tax_amount), 5000);
  const taxJanRetry = await db.query(
    "select public.calculate_monthly_tax(2026, 1) as result"
  );
  assert.equal(taxJanRetry.rows[0].result.idempotent, true);
  const taxJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [taxJan.rows[0].result.accrual_journal_id]
  );
  assert.equal(Number(taxJournal.rows[0].debit), 5000);
  assert.equal(Number(taxJournal.rows[0].credit), 5000);
  const taxPaid = await db.query(
    "select public.pay_monthly_tax(2026, 1, 5000, '1-100', '2026-02-10T10:00:00+07:00', '2026-02-10', 'NTPN-TEST-001', null) as result"
  );
  assert.equal(taxPaid.rows[0].result.status, "OK");

  const padesJan = await db.query(
    "select public.calculate_pades(2026, 1) as result"
  );
  assert.equal(Number(padesJan.rows[0].result.tier_rate), 0.01);
  assert.equal(Number(padesJan.rows[0].result.amount), 10000);

  const omzetApr = await db.query(
    "select public.post_journal_entry($1::jsonb, 'MANUAL_OMZET_APR', null, 'Omzet April', '2026-04-30') as result",
    [JSON.stringify([
      { account_code: "1-100", debit: 4000000 },
      { account_code: "4-101", credit: 4000000 }
    ])]
  );
  assert.equal(omzetApr.rows[0].result.status, "OK");
  const padesApr = await db.query(
    "select public.calculate_pades(2026, 4) as result"
  );
  assert.equal(Number(padesApr.rows[0].result.tier_rate), 0.1);
  assert.equal(Number(padesApr.rows[0].result.amount), 400000);
  const padesMay = await db.query(
    "select public.calculate_pades(2026, 5) as result"
  );
  assert.equal(Number(padesMay.rows[0].result.amount), 0);
  await assert.rejects(
    db.query("select public.calculate_pades(2026, 6, 0.02, 'salah') as result"),
    /approval/
  );

  const taxPadesRecap = await db.query(
    "select public.get_tax_pades_recap(2026) as result"
  );
  assert.equal(taxPadesRecap.rows[0].result.rows.length, 12);
  assert.equal(Number(taxPadesRecap.rows[0].result.totals.tax_amount), 5000);
  assert.equal(Number(taxPadesRecap.rows[0].result.totals.pades_amount), 410000);

  console.log("P13 OK: tutup bulan, lock, reopen approval, tutup tahun, reversal, grace/catch-up");
  const lpj = await db.query("select public.get_lpj_bundle(2026) as result");
  assert.equal(lpj.rows[0].result.page_count, 28);
  assert.equal(lpj.rows[0].result.months.length, 12);
  assert.equal(lpj.rows[0].result.months[0].income_statement.report_type, "INCOME_STATEMENT");
  assert.equal(lpj.rows[0].result.months[11].balance_sheet.report_type, "BALANCE_SHEET");
  assert.equal(lpj.rows[0].result.annual_income_statement.report_type, "INCOME_STATEMENT");
  assert.equal(lpj.rows[0].result.annual_balance_sheet.report_type, "BALANCE_SHEET");
  assert.equal(lpj.rows[0].result.tax_pades.rows.length, 12);

  console.log("P14 OK: pajak 0,5%, tier bagi hasil 1%/10%/0, bayar, rekap 12 bulan");
  // P15: aset, penyusutan bulan penuh, pelepasan, payroll unik, dan slip.
  const land = await db.query(
    "select public.add_asset('LAND-01', 'Tanah Desa', 'Tanah', true, '2026-01-05', '2026-01-05', 10000000, null, '1-210', '1-100', 0, false) as result"
  );
  assert.equal(land.rows[0].result.status, "OK");
  const asset = await db.query(
    "select public.add_asset('EQ-01', 'Komputer Kasir', 'Peralatan', false, '2026-01-10', '2026-01-10', 2400000, 48, '1-220', '1-100', 0, true) as result"
  );
  assert.equal(asset.rows[0].result.status, "OK");
  const depJan = await db.query("select public.run_monthly_depreciation(2026, 1) as result");
  assert.equal(Number(depJan.rows[0].result.processed_assets), 1);
  assert.equal(Number(depJan.rows[0].result.total_depreciation), 50000);
  const depJanRetry = await db.query("select public.run_monthly_depreciation(2026, 1) as result");
  assert.equal(Number(depJanRetry.rows[0].result.processed_assets), 0);
  const depCatchUp = await db.query("select public.run_depreciation_catch_up(2026, 12) as result");
  assert.equal(Number(depCatchUp.rows[0].result.total_depreciation), 550000);
  const assetRegister = await db.query("select public.get_asset_register() as result");
  const computer = assetRegister.rows[0].result.rows.find((row) => row.asset_code === "EQ-01");
  const landRow = assetRegister.rows[0].result.rows.find((row) => row.asset_code === "LAND-01");
  assert.equal(Number(computer.accumulated_depreciation), 600000);
  assert.equal(Number(computer.book_value), 1800000);
  assert.equal(Number(landRow.accumulated_depreciation), 0);
  const disposal = await db.query(
    "select public.dispose_asset($1, '2026-12-20', 2000000, '1-100', 'Dijual setelah pemakaian') as result",
    [asset.rows[0].result.asset_id]
  );
  assert.equal(disposal.rows[0].result.status, "OK");
  assert.equal(Number(disposal.rows[0].result.book_value), 1800000);
  assert.equal(Number(disposal.rows[0].result.gain_loss), 200000);
  const disposalJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [disposal.rows[0].result.journal_id]
  );
  assert.equal(Number(disposalJournal.rows[0].debit), Number(disposalJournal.rows[0].credit));

  const employee = await db.query(
    "select public.upsert_employee('EMP-01', 'Siti Kasir', 'Kasir', 500000, 100000, 25000, true, null) as result"
  );
  const employeeId = employee.rows[0].result.employee_id;
  const payroll = await db.query(
    "select public.create_payroll($1, 2026, 12, null, null, null) as result",
    [employeeId]
  );
  assert.equal(Number(payroll.rows[0].result.net_salary), 575000);
  await assert.rejects(
    db.query("select public.create_payroll($1, 2026, 12, null, null, null) as result", [employeeId]),
    /sudah ada/
  );
  const payrollPaid = await db.query(
    "select public.pay_payroll($1, '1-100', '2026-12-25T10:00:00+07:00') as result",
    [payroll.rows[0].result.payroll_id]
  );
  assert.equal(payrollPaid.rows[0].result.status, "OK");
  const payrollJournal = await db.query(
    "select coalesce(sum(debit),0)::numeric as debit, coalesce(sum(credit),0)::numeric as credit from public.journal_lines where journal_id = $1",
    [payrollPaid.rows[0].result.journal_id]
  );
  assert.equal(Number(payrollJournal.rows[0].debit), 575000);
  assert.equal(Number(payrollJournal.rows[0].credit), 575000);
  const slip = await db.query(
    "select public.get_payroll_slip($1) as result",
    [payroll.rows[0].result.payroll_id]
  );
  assert.equal(slip.rows[0].result.employee_name, "Siti Kasir");
  assert.equal(Number(slip.rows[0].result.net_salary), 575000);
  const payrollHistory = await db.query("select public.get_payroll_history(2026) as result");
  assert.equal(payrollHistory.rows[0].result.rows.length, 1);

  console.log("P14 LPJ OK: sumber 28 halaman = 12 LR + 12 Neraca + 2 rekap + 2 tahunan");
  // P16: rotasi first-open, verify-before-delete, arsip, kompaksi, saldo ringkas.
  await db.query(
    "select public.register_drive_file('lpj-2027-verified', 2027, 'LAPORAN', 'LPJ-2027.pdf', 'application/pdf', 8888, 'lpj2027sha', false, $1::jsonb, true) as result",
    [JSON.stringify({ document_type: "LPJ", pages: 28 })]
  );
  await db.query(
    "select public.register_drive_file('permanent-logo', 2020, 'LOGO', 'logo.png', 'image/png', 999, 'logosha', true, '{}'::jsonb, true) as result"
  );
  const rotationStart = await db.query(
    "select public.begin_drive_rotation(2028, 'FIRST_OPEN') as result"
  );
  assert.equal(rotationStart.rows[0].result.status, "OK");
  assert.equal(rotationStart.rows[0].result.previous_year, 2027);
  assert.equal(rotationStart.rows[0].result.delete_through_year, 2026);
  const rotationRunId = rotationStart.rows[0].result.run_id;
  await assert.rejects(
    db.query("select public.get_rotation_delete_candidates($1) as result", [rotationRunId]),
    /verifikasi/
  );
  await assert.rejects(
    db.query(
      "select public.verify_rotation_recap($1, 'drive-file-report-2026') as result",
      [rotationRunId]
    ),
    /terverifikasi/
  );
  const rotationVerified = await db.query(
    "select public.verify_rotation_recap($1, 'lpj-2027-verified') as result",
    [rotationRunId]
  );
  assert.equal(rotationVerified.rows[0].result.status, "VERIFIED");
  const rotationCandidates = await db.query(
    "select public.get_rotation_delete_candidates($1) as result",
    [rotationRunId]
  );
  assert.ok(rotationCandidates.rows[0].result.rows.some((row) => row.drive_file_id === "drive-file-report-2026"));
  assert.ok(!rotationCandidates.rows[0].result.rows.some((row) => row.drive_file_id === "permanent-logo"));
  assert.ok(!rotationCandidates.rows[0].result.rows.some((row) => row.drive_file_id === "lpj-2027-verified"));
  const deletedMark = await db.query(
    "select public.mark_rotation_files_deleted($1, array['drive-file-report-2026']) as result",
    [rotationRunId]
  );
  assert.equal(Number(deletedMark.rows[0].result.files_deleted_now), 1);
  assert.equal(Number(deletedMark.rows[0].result.bytes_freed_now), 2048);

  const compactionArchive = await db.query(
    "select public.prepare_year_compaction(2026, 2028) as result"
  );
  assert.equal(compactionArchive.rows[0].result.archive_type, "BUMDES_YEAR_COMPACTION");
  assert.ok(compactionArchive.rows[0].result.journals.length > 0);
  await db.query(
    "select public.register_drive_file('archive-2026-json', 2026, 'ARSIP', 'arsip-2026.json', 'application/json', $1, 'archive2026sha', false, '{}'::jsonb, true) as result",
    [JSON.stringify(compactionArchive.rows[0].result).length]
  );
  const compacted = await db.query(
    "select public.complete_year_compaction(2026, 2028, 'archive-2026-json') as result"
  );
  assert.equal(compacted.rows[0].result.status, "COMPACTED");
  assert.ok(Number(compacted.rows[0].result.deleted_journals) > 0);
  assert.ok(Number(compacted.rows[0].result.summaries) > 0);
  const oldJournals = await db.query(
    "select count(*)::int as count from public.journals where store_id = $1 and journal_date between '2026-01-01' and '2026-12-31'",
    [storeId]
  );
  assert.equal(oldJournals.rows[0].count, 0);
  const summaryRows = await db.query(
    "select count(*)::int as count from public.year_summaries where store_id = $1 and fiscal_year = 2026 and verified_at is not null",
    [storeId]
  );
  assert.ok(summaryRows.rows[0].count > 0);
  const compactionYears = await db.query(
    "select public.get_compaction_years(2028) as result"
  );
  assert.ok(compactionYears.rows[0].result.years.includes(2026));
  const rotationFinished = await db.query(
    "select public.finish_drive_rotation($1, array[2026]) as result",
    [rotationRunId]
  );
  assert.equal(rotationFinished.rows[0].result.status, "COMPLETED");
  const rotationHistory = await db.query("select public.get_rotation_history() as result");
  assert.ok(rotationHistory.rows[0].result.rows.some((row) => row.status === "COMPLETED"));

  console.log("P15 OK: aset, tanah tanpa susut, penyusutan+catch-up, disposal, payroll unik/slip");
  // P17: cleaner server, retensi 30 hari, draf yatim, dan transparansi.
  await db.query("select public.create_notification('TEST', 'Baca lama', 'hapus') as result");
  await db.query("select public.create_notification('TEST', 'Belum baca', 'simpan') as result");
  await db.query("select public.create_notification('TEST', 'Baca baru', 'simpan') as result");
  await db.query(
    `update public.notifications
     set is_read = true,
         read_at = case title
           when 'Baca lama' then now() - interval '31 days'
           else now() - interval '2 days'
         end
     where store_id = $1 and category = 'TEST' and title in ('Baca lama', 'Baca baru')`,
    [storeId]
  );
  await db.query(
    `insert into public.drafts(store_id, device_id, draft_type, title, is_active, posted_at, discarded_at)
     values
      ($1, $2, 'SALE', 'Draf aktif', true, null, null),
      ($1, $2, 'SALE', 'Draf terposting', false, now(), null),
      ($1, $2, 'SALE', 'Draf batal', false, null, now())`,
    [storeId, ids.device]
  );
  const serverClean = await db.query(
    "select public.run_server_cleaner(30) as result"
  );
  assert.equal(Number(serverClean.rows[0].result.notifications_deleted), 1);
  assert.equal(Number(serverClean.rows[0].result.drafts_deleted), 2);
  const cleanerRecord = await db.query(
    "select public.record_cleaner_run(7, 4096, 'COMPLETED', $1::jsonb) as result",
    [JSON.stringify({ skipped_locked: 1, protected: ["token sesi", "device_id"] })]
  );
  assert.equal(cleanerRecord.rows[0].result.status, "OK");
  const cleanerStatus = await db.query(
    "select public.get_cleaner_status() as result"
  );
  assert.equal(cleanerStatus.rows[0].result.interval_minutes, 30);
  assert.equal(Number(cleanerStatus.rows[0].result.last_run.bytes_freed), 4096);
  assert.ok(cleanerStatus.rows[0].result.protected.includes("buffer draf Hot Exit aktif"));
  const remainingNotifications = await db.query(
    "select count(*)::int as count from public.notifications where store_id = $1 and category = 'TEST'",
    [storeId]
  );
  assert.equal(remainingNotifications.rows[0].count, 2);
  const remainingDrafts = await db.query(
    "select count(*)::int as count from public.drafts where store_id = $1 and title like 'Draf%'",
    [storeId]
  );
  assert.equal(remainingDrafts.rows[0].count, 1);

  console.log("P16 OK: first-open verify-before-delete, aset permanen aman, arsip+kompaksi, year_summaries");
  // P18: Bell Badge, banner 4 detik state, log terpusat, mark read/all.
  await db.query("select public.mark_all_notifications_read() as result");
  const notif1 = await db.query(
    "select public.create_notification('P18', 'Pertama', 'Isi pertama', $1::jsonb) as result",
    [JSON.stringify({ sequence: 1 })]
  );
  const notif2 = await db.query(
    "select public.create_notification('P18', 'Kedua', 'Isi kedua', $1::jsonb) as result",
    [JSON.stringify({ sequence: 2 })]
  );
  await db.query(
    "select public.create_notification('P18', 'Ketiga', 'Isi ketiga', '{}'::jsonb) as result"
  );
  const notificationFeed = await db.query(
    "select public.get_notifications(50, null, false, null) as result"
  );
  assert.equal(Number(notificationFeed.rows[0].result.unread_count), 3);
  assert.equal(notificationFeed.rows[0].result.badge, "3");
  assert.equal(notificationFeed.rows[0].result.rows[0].title, "Ketiga");
  const unreadOnly = await db.query(
    "select public.get_notifications(50, null, true, null) as result"
  );
  assert.equal(unreadOnly.rows[0].result.rows.length, 3);
  const markOne = await db.query(
    "select public.mark_notification_read($1) as result",
    [notif1.rows[0].result.id]
  );
  assert.equal(Number(markOne.rows[0].result.marked), 1);
  const afterOne = await db.query("select public.get_notifications() as result");
  assert.equal(Number(afterOne.rows[0].result.unread_count), 2);
  const markAll = await db.query("select public.mark_all_notifications_read() as result");
  assert.ok(Number(markAll.rows[0].result.marked) >= 2);
  const afterAll = await db.query("select public.get_notifications() as result");
  assert.equal(Number(afterAll.rows[0].result.unread_count), 0);
  assert.equal(afterAll.rows[0].result.badge, "0");
  const synced = await db.query(
    "select public.get_notifications(50, null, false, now() - interval '1 hour') as result"
  );
  assert.ok(synced.rows[0].result.server_time);

  console.log("P17 OK: cleaner 30 menit, retensi notifikasi, draf yatim, protected, transparansi");
  // P20: audit chain, hardening, QC gate, dan checklist go-live.
  const audit = await db.query("select public.verify_audit_chain() as result");
  assert.equal(audit.rows[0].result.valid, true);
  assert.ok(Number(audit.rows[0].result.entries_checked) > 0);
  const security = await db.query("select public.get_security_status() as result");
  assert.equal(security.rows[0].result.status, "PASS");
  assert.deepEqual(security.rows[0].result.tables_without_rls, []);
  assert.equal(Number(security.rows[0].result.unbalanced_journals), 0);
  assert.equal(security.rows[0].result.device_limit_ok, true);
  const qcGate = await db.query("select public.run_qc_gate() as result");
  assert.equal(qcGate.rows[0].result.status, "PASS");
  assert.ok(qcGate.rows[0].result.checks.every((check) => check.pass === true));
  const goLive = await db.query("select public.get_go_live_checklist() as result");
  assert.ok(["READY", "PENDING"].includes(goLive.rows[0].result.status));
  assert.ok(goLive.rows[0].result.items.some((item) => item.id === "SECURITY" && item.pass === true));

  // P21: OTP MFA, resend cooldown, tiga kali salah, kedaluwarsa, dan trusted device.
  const mfaChallenge1 = "60000000-0000-4000-8000-000000000001";
  const mfaChallenge2 = "60000000-0000-4000-8000-000000000002";
  const mfaChallenge3 = "60000000-0000-4000-8000-000000000003";
  const goodHmac = "a".repeat(64);
  const badHmac = "b".repeat(64);

  await asServiceRole(db);
  const createdOtp = await db.query(
    `select public.create_mfa_otp_challenge(
       $1, $2, $3, $4, 'email', 'ka***@example.test', $5, 300
     ) as result`,
    [mfaChallenge1, ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(createdOtp.rows[0].result.status, "OK");
  assert.equal(createdOtp.rows[0].result.resend_after_seconds, 60);
  const cooldown = await db.query(
    `select public.create_mfa_otp_challenge(
       $1, $2, $3, $4, 'email', 'ka***@example.test', $5, 300
     ) as result`,
    ["60000000-0000-4000-8000-000000000009", ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(cooldown.rows[0].result.status, "RESEND_COOLDOWN");
  assert.equal(cooldown.rows[0].result.challenge_id, mfaChallenge1);
  assert.ok(cooldown.rows[0].result.resend_after_seconds > 0);

  for (const expected of ["INVALID_CODE", "INVALID_CODE", "TOO_MANY_ATTEMPTS"]) {
    const attempt = await db.query(
      `select public.verify_mfa_otp_challenge($1, $2, $3, $4, $5) as result`,
      [mfaChallenge1, ids.user, ids.device, ids.session, badHmac]
    );
    assert.equal(attempt.rows[0].result.status, expected);
  }
  const usedAfterLimit = await db.query(
    `select public.verify_mfa_otp_challenge($1, $2, $3, $4, $5) as result`,
    [mfaChallenge1, ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(usedAfterLimit.rows[0].result.status, "INVALIDATED");
  const cooldownAfterInvalid = await db.query(
    `select public.create_mfa_otp_challenge(
       $1, $2, $3, $4, 'email', 'ka***@example.test', $5, 300
     ) as result`,
    ["60000000-0000-4000-8000-000000000009", ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(cooldownAfterInvalid.rows[0].result.status, "RESEND_COOLDOWN");
  assert.equal(cooldownAfterInvalid.rows[0].result.challenge_active, false);
  assert.equal(
    cooldownAfterInvalid.rows[0].result.challenge_id,
    undefined,
    "kode yang sudah tiga kali salah tidak boleh dihidupkan kembali"
  );

  await db.exec("reset role");
  await db.query(
    "update public.auth_otp_challenges set created_at = now() - interval '2 minutes' where id = $1",
    [mfaChallenge1]
  );
  await asServiceRole(db);
  const secondOtp = await db.query(
    `select public.create_mfa_otp_challenge(
       $1, $2, $3, $4, 'email', 'ka***@example.test', $5, 300
     ) as result`,
    [mfaChallenge2, ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(secondOtp.rows[0].result.status, "OK");
  const verifiedOtp = await db.query(
    `select public.verify_mfa_otp_challenge($1, $2, $3, $4, $5) as result`,
    [mfaChallenge2, ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(verifiedOtp.rows[0].result.status, "OK");
  assert.equal(verifiedOtp.rows[0].result.trusted, true);
  const reusedOtp = await db.query(
    `select public.verify_mfa_otp_challenge($1, $2, $3, $4, $5) as result`,
    [mfaChallenge2, ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(reusedOtp.rows[0].result.status, "USED");

  await db.exec("reset role");
  await db.query(
    `insert into public.auth_otp_challenges(
       id, user_id, store_id, device_id, auth_session_id, channel,
       destination_hint, code_hmac, expires_at, created_at
     ) values (
       $1, $2, $3, $4, $6, 'whatsapp', '+62******01', $5,
       now() - interval '1 second', now() - interval '6 minutes'
     )`,
    [mfaChallenge3, ids.user, storeId, ids.device, goodHmac, ids.session]
  );
  await asServiceRole(db);
  const expiredOtp = await db.query(
    `select public.verify_mfa_otp_challenge($1, $2, $3, $4, $5) as result`,
    [mfaChallenge3, ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(expiredOtp.rows[0].result.status, "EXPIRED");

  const crossSessionChallenge = "60000000-0000-4000-8000-000000000004";
  await db.exec("reset role");
  await db.query(
    `insert into public.auth_otp_challenges(
       id, user_id, store_id, device_id, auth_session_id, channel,
       destination_hint, code_hmac, expires_at
     ) values ($1, $2, $3, $4, $5, 'email', 'ka***@example.test', $6, now() + interval '5 minutes')`,
    [crossSessionChallenge, ids.user, storeId, ids.device, ids.otherSession, goodHmac]
  );
  await asServiceRole(db);
  const crossSessionVerify = await db.query(
    `select public.verify_mfa_otp_challenge($1, $2, $3, $4, $5) as result`,
    [crossSessionChallenge, ids.user, ids.device, ids.session, goodHmac]
  );
  assert.equal(
    crossSessionVerify.rows[0].result.status,
    "INVALID_CODE",
    "tantangan OTP tidak boleh diverifikasi oleh sesi Auth lain"
  );

  // Baris perangkat pending tidak dihitung sebagai slot aktif pada gate keamanan.
  await db.exec("reset role");
  await db.query(
    `insert into public.devices(id, store_id, computer_name)
     values ('30000000-0000-4000-8000-000000000098', $1, 'PC-PENDING')`,
    [storeId]
  );

  await asAuthenticated(db, ids.user, ids.device);
  const stillTrusted = await db.query("select app.is_active_device() as active");
  assert.equal(stillTrusted.rows[0].active, true);

  // Sesi pending/login baru tidak boleh menumpang device trusted lewat header.
  await asAuthenticated(db, ids.user, ids.device, ids.otherSession);
  const spoofedSession = await db.query("select app.is_active_device() as active");
  assert.equal(spoofedSession.rows[0].active, false);
  const newSessionRegistration = await db.query(
    "select public.register_device($1, 'KASIR-PC', '') as result",
    [ids.device]
  );
  assert.equal(newSessionRegistration.rows[0].result.status, "OTP_REQUIRED");
  const pendingSessionRead = await db.query("select id from public.products limit 1");
  assert.equal(
    pendingSessionRead.rows.length,
    0,
    "sesi yang belum lolos OTP tidak boleh membaca data kasir"
  );
  const spoofedLogout = await db.query(
    "select public.mark_device_logged_out($1) as result",
    [ids.device]
  );
  assert.equal(spoofedLogout.rows[0].result.status, "DEVICE_NOT_FOUND");
  await asAuthenticated(db, ids.user, ids.device);
  const stillTrustedAfterSpoof = await db.query(
    "select app.is_active_device() as active"
  );
  assert.equal(stillTrustedAfterSpoof.rows[0].active, true);

  const securityWithPending = await db.query("select public.get_security_status() as result");
  assert.equal(securityWithPending.rows[0].result.active_devices, 2);
  assert.equal(securityWithPending.rows[0].result.device_limit_ok, true);
  assert.equal(securityWithPending.rows[0].result.status, "PASS");
  await assert.rejects(
    db.query("select id from public.auth_otp_challenges limit 1"),
    /permission denied/i,
    "tantangan OTP tidak boleh dibaca langsung oleh klien"
  );

  const logoutOtherDevice = await db.query(
    "select public.mark_device_logged_out($1) as result",
    [ids.thirdDevice]
  );
  assert.equal(logoutOtherDevice.rows[0].result.status, "DEVICE_MISMATCH");
  await asAuthenticated(db, ids.user, ids.thirdDevice);
  const otherStillTrusted = await db.query("select app.is_active_device() as active");
  assert.equal(
    otherStillTrusted.rows[0].active,
    true,
    "perangkat lain tidak boleh dilogoutkan oleh sesi perangkat ini"
  );
  await asAuthenticated(db, ids.user, ids.device);

  const loggedOut = await db.query(
    "select public.mark_device_logged_out($1) as result",
    [ids.device]
  );
  assert.equal(loggedOut.rows[0].result.status, "OTP_REQUIRED");
  const noLongerTrusted = await db.query("select app.is_active_device() as active");
  assert.equal(noLongerTrusted.rows[0].active, false);

  console.log("P21 OK: OTP hash HMAC, TTL, 3 salah, cooldown 60 detik, sekali pakai, trusted device");
  console.log("P18 OK: Bell Badge, unread 99+, mark read/all, feed terbaru, log sync server");
  console.log("P20 OK: audit chain, RLS, balance, batas perangkat, QC gate, go-live checklist");
  console.log(`Schema OK: ${expectedTables.length} tabel wajib + RLS seluruh tabel publik`);
  console.log("P2 OK: batas atomik 3 perangkat, Kelola Perangkat, revoke real-time, jeda login");
  console.log("P3 OK: draf version anti-overwrite, workspace, hapus hanya setelah posting");
} finally {
  await db.close();
}
