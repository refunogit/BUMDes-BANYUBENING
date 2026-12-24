<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        // Katalog loket v3.3.2: tanda "Populer" + status ketersediaan di loket.
        Schema::table('digital_services', function (Blueprint $table) {
            $table->boolean('is_popular')->default(false)->after('price_note');
            $table->boolean('is_available')->default(true)->after('is_popular');
        });
    }

    public function down(): void
    {
        Schema::table('digital_services', function (Blueprint $table) {
            $table->dropColumn(['is_popular', 'is_available']);
        });
    }
};
