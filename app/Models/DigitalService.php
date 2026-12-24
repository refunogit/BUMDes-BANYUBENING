<?php

namespace App\Models;

use App\Enums\DigitalServiceCategory;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;

/**
 * Layanan pembayaran/loket BUMDes yang dipromosikan di publik (bersifat
 * INFORMASI — BUKAN transaksi online): listrik PLN & token, PDAM, pulsa &
 * paket data, e-wallet (DANA, GoPay, OVO, GrabPay, ShopeePay), BPJS,
 * internet/TV kabel, top up game, pajak PBB & iuran, dll.
 *
 * - is_active    : tayang/tidak di publik (sembunyikan total).
 * - is_available : layanan benar-benar sudah ada di loket. Bila false,
 *                  layanan disembunyikan dari publik dan ditandai
 *                  "Belum Tersedia" di panel — admin bisa menyiapkan
 *                  layanan masa depan lebih dulu, lalu menampilkannya.
 * - is_popular   : tanda "Populer" pada kartu katalog.
 */
class DigitalService extends Model
{
    protected $fillable = [
        'category', 'name', 'operators', 'description', 'price_note',
        'is_active', 'is_available', 'is_popular', 'urutan',
    ];

    protected $attributes = [
        'is_active' => true,
        'is_available' => true,
        'is_popular' => false,
        'urutan' => 0,
    ];

    protected function casts(): array
    {
        return [
            'is_active' => 'boolean',
            'is_available' => 'boolean',
            'is_popular' => 'boolean',
            'urutan' => 'integer',
        ];
    }

    public function categoryEnum(): DigitalServiceCategory
    {
        return DigitalServiceCategory::from($this->category);
    }

    public function scopeActive(Builder $query): Builder
    {
        return $query->where('is_active', true);
    }

    public function scopeAvailable(Builder $query): Builder
    {
        return $query->where('is_available', true);
    }

    public function scopeOrdered(Builder $query): Builder
    {
        return $query->orderBy('urutan')->orderBy('id');
    }
}
