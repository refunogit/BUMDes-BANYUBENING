<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;

/**
 * Baris laporan keuangan (laba rugi / arus kas / neraca / perubahan modal).
 * is_total = true berarti baris penjumlahan (ditampilkan tebal berwarna).
 */
class FinancialReport extends Model
{
    use HasFactory;

    protected $fillable = [
        'period', 'report_type', 'item_group', 'label', 'amount', 'is_total', 'urutan',
    ];

    protected $casts = ['amount' => 'integer', 'is_total' => 'boolean', 'urutan' => 'integer'];

    /** Periode tersedia (untuk pilihan admin & laporan terbaru di publik). */
    public static function availablePeriods(): array
    {
        return static::query()
            ->select('period')
            ->distinct()
            ->orderByDesc('period')
            ->pluck('period')
            ->all();
    }
}
