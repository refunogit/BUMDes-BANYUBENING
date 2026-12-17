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
  "20261217000400_p3_hot_exit.sql"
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
  product: "40000000-0000-4000-8000-000000000001",
  otherProduct: "40000000-0000-4000-8000-000000000002",
  draft: "50000000-0000-4000-8000-000000000001"
};

function sqlLiteral(value) {
  return `'${String(value).replaceAll("'", "''")}'`;
}

async function setIdentity(db, userId, deviceId) {
  await db.query("select set_config('request.jwt.claim.sub', $1, false)", [userId]);
  await db.query("select set_config('request.headers', $1, false)", [
    JSON.stringify({ "x-device-id": deviceId })
  ]);
}

async function asAuthenticated(db, userId, deviceId) {
  await db.exec("reset role");
  await setIdentity(db, userId, deviceId);
  await db.exec("set role authenticated");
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
    "notifications", "text_templates", "audit_log"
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
    "insert into public.devices(id, store_id, computer_name) values ($1, $2, 'KASIR-PC'), ($3, $4, 'PC-LAIN')",
    [ids.device, storeId, ids.otherDevice, otherStoreId]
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
  const firstRegistration = await db.query(
    "select public.register_device($1, 'KASIR-PC', 'Kasir utama') as result",
    [ids.device]
  );
  assert.equal(firstRegistration.rows[0].result.status, "OK");

  for (const [deviceId, name] of [
    [ids.secondDevice, "LAPTOP-KASIR"],
    [ids.thirdDevice, "TABLET-KASIR"]
  ]) {
    const registration = await db.query(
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

  const replacement = await db.query(
    "select public.register_device($1, 'PC-PENGGANTI', '') as result",
    [ids.unknownDevice]
  );
  assert.equal(replacement.rows[0].result.status, "OK");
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

  console.log("RLS OK: bootstrap, device aktif, device asing, isolasi tenant, revoke, dan anon");
  console.log("P2 OK: batas atomik 3 perangkat, Kelola Perangkat, revoke real-time, jeda login");
  console.log("P3 OK: draf version anti-overwrite, workspace, hapus hanya setelah posting");
  console.log(`Schema OK: ${expectedTables.length} tabel wajib + RLS seluruh tabel publik`);
  console.log("P2 OK: batas atomik 3 perangkat, Kelola Perangkat, revoke real-time, jeda login");
  console.log(`Schema OK: ${expectedTables.length} tabel wajib + RLS seluruh tabel publik`);
} finally {
  await db.close();
}
