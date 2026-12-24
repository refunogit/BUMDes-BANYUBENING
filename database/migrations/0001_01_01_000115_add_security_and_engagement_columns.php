<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * Kolom tambahan:
 * - users.last_login_at / last_login_ip : audit trail login sederhana.
 * - posts.views_count                   : penghitung pembaca berita.
 * - units.kontak_unit                   : kontak per unit usaha (spesifikasi unit_usaha).
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->timestamp('last_login_at')->nullable()->after('is_active');
            $table->string('last_login_ip', 45)->nullable()->after('last_login_at');
        });

        Schema::table('posts', function (Blueprint $table) {
            $table->unsignedBigInteger('views_count')->default(0)->after('status');
        });

        Schema::table('units', function (Blueprint $table) {
            $table->string('kontak_unit')->nullable()->after('description');
        });
    }

    public function down(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->dropColumn(['last_login_at', 'last_login_ip']);
        });

        Schema::table('posts', function (Blueprint $table) {
            $table->dropColumn('views_count');
        });

        Schema::table('units', function (Blueprint $table) {
            $table->dropColumn('kontak_unit');
        });
    }
};
