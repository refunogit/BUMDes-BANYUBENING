<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

/**
 * Addendum BSSN (24 Desember 2026):
 * - users.role dinormalisasi ke nilai tunggal "superadmin" (keputusan pemilik
 *   produk: hanya ada satu peran; kolom dipertahankan untuk ekspansi).
 * - users.password_changed_at: null = sandi bawaan belum diganti ->
 *   middleware password.changed memaksa penggantian saat login pertama.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->timestamp('password_changed_at')->nullable()->after('last_login_ip');
        });

        // Normalisasi peran lama (admin/editor/director) -> superadmin.
        DB::table('users')->whereNotIn('role', ['superadmin'])->update(['role' => 'superadmin']);
    }

    public function down(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->dropColumn('password_changed_at');
        });
    }
};
