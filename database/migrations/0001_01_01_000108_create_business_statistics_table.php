<?php

use App\Enums\StatisticPeriod;
use App\Enums\StatisticStatus;
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('business_statistics', function (Blueprint $table) {
            $table->id();
            $table->foreignId('unit_id')->constrained('units')->cascadeOnDelete();
            $table->string('period_type')->default(StatisticPeriod::Monthly->value);
            $table->string('period'); // YYYY-MM (bulanan) | YYYY (tahunan)
            $table->decimal('omzet', 18, 2)->default(0);
            $table->decimal('revenue', 18, 2)->default(0); // pendapatan
            $table->decimal('profit', 18, 2)->default(0); // laba
            $table->foreignId('submitted_by')->nullable()->constrained('users')->nullOnDelete();
            $table->foreignId('approved_by')->nullable()->constrained('users')->nullOnDelete();
            $table->string('status')->default(StatisticStatus::Draft->value);
            $table->timestamp('submitted_at')->nullable();
            $table->timestamp('approved_at')->nullable();
            $table->text('rejection_reason')->nullable();
            $table->unsignedInteger('version')->default(1);
            $table->text('notes')->nullable();
            $table->timestamps();
            $table->softDeletes();

            $table->unique(['unit_id', 'period_type', 'period', 'version'], 'uniq_stat_unit_period');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('business_statistics');
    }
};
