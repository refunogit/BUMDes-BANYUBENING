<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * Addendum v3.3 — Pembayaran Listrik Desa (BSSN & privasi warga):
 * - electricity_customers: data pelanggan tetap (nama + ID pelanggan) sekali
 *   diinput, dipakai ulang setiap bulan.
 * - electricity_bills: tagihan per bulan (period YYYY-MM); direset otomatis
 *   tiap awal bulan oleh command bumdes:electricity:reset (data bulan lama
 *   terhapus — meminimalkan retensi data pribadi warga).
 * Total tagihan dihitung saat tampil (tagihan + admin bank + biaya layanan
 * + denda bila masuk jendela denda), tidak disimpan ganda.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::create('electricity_customers', function (Blueprint $table) {
            $table->id();
            $table->string('customer_code', 30)->unique(); // ID pelanggan
            $table->string('name', 120);
            $table->string('tariff', 40)->nullable(); // tarif/daya, mis. "1300 VA"
            $table->boolean('is_active')->default(true);
            $table->timestamps();
        });

        Schema::create('electricity_bills', function (Blueprint $table) {
            $table->id();
            $table->foreignId('electricity_customer_id')->constrained()->cascadeOnDelete();
            $table->string('period', 7); // YYYY-MM
            $table->unsignedInteger('usage_kwh')->default(0); // pemakaian
            $table->unsignedBigInteger('base_amount')->default(0); // tagihan listrik
            $table->unsignedBigInteger('admin_bank_fee')->default(0); // admin bank
            $table->unsignedBigInteger('service_fee')->default(0); // biaya layanan
            $table->unsignedBigInteger('fine_amount')->default(0); // denda (jika jatuh tempo)
            $table->timestamps();

            $table->unique(['electricity_customer_id', 'period']);
            $table->index('period');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('electricity_bills');
        Schema::dropIfExists('electricity_customers');
    }
};
