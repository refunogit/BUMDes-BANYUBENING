<?php

use App\Enums\StatisticStatus;
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('statistic_approvals', function (Blueprint $table) {
            $table->id();
            $table->foreignId('business_statistic_id')->constrained('business_statistics')->cascadeOnDelete();
            $table->foreignId('approver_id')->nullable()->constrained('users')->nullOnDelete();
            $table->string('action'); // approved | rejected | submitted | withdrawn | updated
            $table->text('reason')->nullable();
            $table->string('from_status')->nullable();
            $table->string('to_status')->nullable();
            $table->json('snapshot')->nullable();
            $table->timestamps();
            $table->softDeletes();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('statistic_approvals');
    }
};
