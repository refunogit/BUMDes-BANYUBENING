<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * Tagihan listrik per pelanggan per bulan. Status masa aktif/tenggang/denda
 * TIDAK disimpan — dihitung otomatis dari tanggal saat ditampilkan
 * (1-15 aktif, 16-20 tenggang, 21-akhir denda).
 */
class ElectricityBill extends Model
{
    use HasFactory;

    protected $fillable = [
        'electricity_customer_id', 'period', 'usage_kwh', 'base_amount',
        'admin_bank_fee', 'service_fee', 'fine_amount',
    ];

    protected $casts = ['usage_kwh' => 'integer'];

    public function customer(): BelongsTo
    {
        return $this->belongsTo(ElectricityCustomer::class, 'electricity_customer_id');
    }

    /** Hari tanggal saat ini (untuk penentuan status). */
    public static function currentDay(): int
    {
        return (int) now()->format('j');
    }

    public function isInDendaWindow(): bool
    {
        return self::currentDay() >= 21;
    }

    /** Total tagihan: tagihan + admin bank + biaya layanan + denda bila jatuh tempo. */
    public function total(?int $day = null): int
    {
        $day ??= self::currentDay();

        return (int) $this->base_amount + (int) $this->admin_bank_fee + (int) $this->service_fee
            + ($day >= 21 ? (int) $this->fine_amount : 0);
    }

    /** Status periode: aktif | tenggang | denda (ikon & warna di tampilan). */
    public function status(?int $day = null): string
    {
        $day ??= self::currentDay();

        return match (true) {
            $day <= 15 => 'aktif',
            $day <= 20 => 'tenggang',
            default => 'denda',
        };
    }
}
