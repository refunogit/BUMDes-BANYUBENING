<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * statistik_desa: angka pencapaian untuk Animated Counter transparansi
 * (mis. Tahun Berdiri, Unit Usaha Aktif, Mitra UMKM, Laporan Terpublikasi).
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::create('statistik_desa', function (Blueprint $table) {
            $table->id();
            $table->string('label', 100);
            $table->unsignedBigInteger('nilai')->default(0);
            $table->integer('urutan')->default(0);
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('statistik_desa');
    }
};
