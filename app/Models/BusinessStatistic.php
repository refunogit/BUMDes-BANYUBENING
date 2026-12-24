<?php

namespace App\Models;

use App\Enums\StatisticPeriod;
use App\Enums\StatisticStatus;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\SoftDeletes;

/**
 * Statistik kinerja unit usaha (omzet, pendapatan, laba - metrik terpisah).
 * Wajib disetujui (approved) sebelum tampil di publik.
 * Perubahan pada data yang sudah approved harus berversi & tercatat di audit.
 */
class BusinessStatistic extends Model
{
    use HasFactory;
    use SoftDeletes;

    protected $fillable = [
        'unit_id',
        'period_type',
        'period',
        'omzet',
        'revenue',
        'profit',
        'submitted_by',
        'approved_by',
        'status',
        'submitted_at',
        'approved_at',
        'rejection_reason',
        'version',
        'notes',
    ];

    protected $casts = [
        'omzet' => 'decimal:2',
        'revenue' => 'decimal:2',
        'profit' => 'decimal:2',
        'period_type' => StatisticPeriod::class,
        'status' => StatisticStatus::class,
        'submitted_at' => 'datetime',
        'approved_at' => 'datetime',
        'version' => 'integer',
    ];

    public function unit(): BelongsTo
    {
        return $this->belongsTo(Unit::class);
    }

    public function submittedBy(): BelongsTo
    {
        return $this->belongsTo(User::class, 'submitted_by');
    }

    public function approvedBy(): BelongsTo
    {
        return $this->belongsTo(User::class, 'approved_by');
    }

    public function approvals(): HasMany
    {
        return $this->hasMany(StatisticApproval::class)->orderByDesc('created_at');
    }

    /** Hanya statistik berstatus approved yang boleh tampil publik. */
    public function scopeApproved(Builder $query): Builder
    {
        return $query->where('status', StatisticStatus::Approved);
    }

    public function isPublic(): bool
    {
        return $this->status === StatisticStatus::Approved;
    }

    public function isSubmitted(): bool
    {
        return $this->status === StatisticStatus::Submitted;
    }

    public function periodLabel(): string
    {
        if ($this->period_type === StatisticPeriod::Yearly) {
            return (string) $this->period;
        }

        $months = [
            1 => 'Januari', 2 => 'Februari', 3 => 'Maret', 4 => 'April',
            5 => 'Mei', 6 => 'Juni', 7 => 'Juli', 8 => 'Agustus',
            9 => 'September', 10 => 'Oktober', 11 => 'November', 12 => 'Desember',
        ];
        [$year, $month] = array_pad(explode('-', (string) $this->period), 2, '');
        $monthName = $months[(int) $month] ?? '';

        return trim("$monthName $year");
    }
}
