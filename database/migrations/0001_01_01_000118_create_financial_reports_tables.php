<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * Addendum v3.3 — Laporan Keuangan BUMDes (infografis animasi di publik;
 * unduhan PDF hanya untuk Super Admin di panel):
 * - financial_reports: baris angka per jenis laporan (laba rugi, arus kas,
 *   neraca, perubahan modal) dengan grup baris & penanda subtotal.
 * - financial_notes: catatan atas laporan keuangan (judul + penjelasan).
 * Semua angka diisi Super Admin dari dokumen resmi — tidak dikarang sistem.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::create('financial_reports', function (Blueprint $table) {
            $table->id();
            $table->string('period', 7); // YYYY-MM
            $table->string('report_type', 30); // laba_rugi | arus_kas | neraca | perubahan_modal
            $table->string('item_group', 40)->nullable(); // mis. beban, kas_masuk, aset
            $table->string('label', 150);
            $table->bigInteger('amount')->nullable(); // rupiah; null = baris teks/subheader
            $table->boolean('is_total')->default(false); // baris penjumlahan
            $table->integer('urutan')->default(0);
            $table->timestamps();

            $table->index(['period', 'report_type']);
        });

        Schema::create('financial_notes', function (Blueprint $table) {
            $table->id();
            $table->string('period', 7);
            $table->string('title', 150);
            $table->text('description');
            $table->integer('urutan')->default(0);
            $table->timestamps();

            $table->index('period');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('financial_notes');
        Schema::dropIfExists('financial_reports');
    }
};
