<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('messages', function (Blueprint $table) {
            $table->id();
            $table->string('name');
            $table->string('email')->nullable();
            $table->string('phone')->nullable();
            $table->string('subject')->nullable();
            $table->text('body');
            $table->timestamp('read_at')->nullable();
            $table->string('ip_address', 45)->nullable();
            $table->timestamps();
            $table->softDeletes();
        });

        Schema::create('daily_visits', function (Blueprint $table) {
            $table->id();
            $table->date('visit_date');
            $table->string('path', 191);
            $table->unsignedBigInteger('visits')->default(1);
            $table->unique(['visit_date', 'path']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('daily_visits');
        Schema::dropIfExists('messages');
    }
};
