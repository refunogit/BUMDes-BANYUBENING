<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * layanan_faq: penjelasan syarat layanan BUMDes (sewa peralatan desa,
 * PAMSIMAS, kemitraan UMKM) dengan accordion halus di halaman publik.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::create('layanan_faq', function (Blueprint $table) {
            $table->id();
            $table->string('pertanyaan', 200);
            $table->text('jawaban');
            $table->integer('urutan')->default(0);
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('layanan_faq');
    }
};
