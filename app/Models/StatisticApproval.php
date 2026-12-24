<?php

namespace App\Models;

use App\Enums\StatisticStatus;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * Riwayat persetujuan / penolakan statistik (versioning & audit).
 */
class StatisticApproval extends Model
{
    use HasFactory;

    protected $fillable = [
        'business_statistic_id',
        'approver_id',
        'action',
        'reason',
        'from_status',
        'to_status',
        'snapshot',
    ];

    protected $casts = [
        'from_status' => StatisticStatus::class,
        'to_status' => StatisticStatus::class,
        'snapshot' => 'array',
    ];

    public function statistic(): BelongsTo
    {
        return $this->belongsTo(BusinessStatistic::class, 'business_statistic_id');
    }

    public function approver(): BelongsTo
    {
        return $this->belongsTo(User::class, 'approver_id');
    }
}
