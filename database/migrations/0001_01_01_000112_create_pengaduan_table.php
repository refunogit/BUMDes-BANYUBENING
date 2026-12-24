<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * Tabel pengaduan & aspirasi masyarakat (fitur unggulan publik).
 * Kolom sesuai spesifikasi: kode_tiket unik, kategori, status, balasan admin.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::create('pengaduan', function (Blueprint $table) {
            $table->id();
            $table->string('kode_tiket')->unique(); // BMD-2026-084
            $table->string('nama_pelapor', 100);
            $table->string('kontak_pelapor', 100);
            $table->string('kategori_aduan', 50); // layanan_unit_usaha | infrastruktur_desa | saran_aspirasi | lainnya
            $table->text('isi_aduan');
            $table->string('lampiran_foto_path')->nullable();
            $table->string('status', 20)->default('menunggu'); // menunggu | diproses | selesai
            $table->text('balasan_admin')->nullable();
            $table->string('ip_address', 45)->nullable();
            $table->timestamps();

            $table->index('status');
            $table->index('created_at');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('pengaduan');
    }
};
