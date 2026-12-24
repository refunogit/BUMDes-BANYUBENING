<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('digital_services', function (Blueprint $table) {
            $table->id();
            $table->string('category', 40)->index(); // enum DigitalServiceCategory (string agar mudah ditambah admin)
            $table->string('name', 100);             // mis. "Pulsa All Operator"
            $table->string('operators', 255)->nullable(); // mis. "Telkomsel, Indosat, XL, Tri, Smartfren"
            $table->string('description', 500)->nullable();
            $table->string('price_note', 100)->nullable(); // mis. "Biaya admin menyesuaikan"
            $table->boolean('is_active')->default(true)->index();
            $table->unsignedSmallInteger('urutan')->default(0);
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('digital_services');
    }
};
