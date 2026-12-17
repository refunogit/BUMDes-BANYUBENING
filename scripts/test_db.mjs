import { PGlite } from "@electric-sql/pglite";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const migrationDir = path.join(root, "supabase", "migrations");
const migrations = [
  "20261217000100_p1_foundation.sql",
  "20261217000200_p1_rls.sql"
];

const ids = {
  user: "10000000-0000-4000-8000-000000000001",
  otherUser: "10000000-0000-4000-8000-000000000002",
  store: "20000000-0000-4000-8000-000000000001",
  otherStore: "20000000-0000-4000-8000-000000000002",
  device: "30000000-0000-4000-8000-000000000001",
  otherDevice: "30000000-0000-4000-8000-000000000002",
  unknownDevice: "30000000-0000-4000-8000-000000000099",
  product: "40000000-0000-4000-8000-000000000001",
  otherProduct: "40000000-0000-4000-8000-000000000002"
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
  await db.query(
    "insert into public.stores(id, owner_user_id, name) values ($1, $2, 'BUMDes Banyu Bening')",
    [ids.store, ids.user]
  );
  await db.query(
    "insert into public.users(id, store_id, display_name, email) values ($1, $2, 'Kasir Utama', 'kasir@example.test')",
    [ids.user, ids.store]
  );

  await db.exec("reset role");
  await db.query(
    "insert into public.stores(id, owner_user_id, name) values ($1, $2, 'Toko Lain')",
    [ids.otherStore, ids.otherUser]
  );
  await db.query(
    "insert into public.users(id, store_id, display_name, email) values ($1, $2, 'Kasir Lain', 'lain@example.test')",
    [ids.otherUser, ids.otherStore]
  );
  await db.query(
    "insert into public.devices(id, store_id, computer_name) values ($1, $2, 'KASIR-PC'), ($3, $4, 'PC-LAIN')",
    [ids.device, ids.store, ids.otherDevice, ids.otherStore]
  );

  await asAuthenticated(db, ids.user, ids.device);
  await db.query(
    "insert into public.products(id, store_id, code, name, category, sale_price) values ($1, $2, 'ATK-001', 'Pensil 2B', 'ATK', 3000)",
    [ids.product, ids.store]
  );
  const ownProduct = await db.query("select code, name from public.products where id = $1", [ids.product]);
  assert.equal(ownProduct.rows.length, 1);
  assert.equal(ownProduct.rows[0].code, "ATK-001");

  await asAuthenticated(db, ids.user, ids.unknownDevice);
  await assert.rejects(
    db.query(
      "insert into public.products(id, store_id, code, name) values ($1, $2, 'ATK-002', 'Produk Ilegal')",
      ["40000000-0000-4000-8000-000000000003", ids.store]
    ),
    /row-level security|permission denied/i,
    "device tak terdaftar harus ditolak RLS"
  );
  const unknownDeviceRead = await db.query("select id from public.products");
  assert.equal(unknownDeviceRead.rows.length, 0, "device tak terdaftar tidak boleh membaca data");

  await db.exec("reset role");
  await db.query(
    "insert into public.products(id, store_id, code, name) values ($1, $2, 'LAIN-001', 'Produk Toko Lain')",
    [ids.otherProduct, ids.otherStore]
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

  console.log("RLS OK: bootstrap, device aktif, device asing, isolasi tenant, revoke, dan anon");
  console.log(`Schema OK: ${expectedTables.length} tabel wajib + RLS seluruh tabel publik`);
} finally {
  await db.close();
}
