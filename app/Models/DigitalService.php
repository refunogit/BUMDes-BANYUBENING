<?php

namespace App\Models;

use App\Enums\DigitalServiceCategory;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;

/**
 * Layanan digital harian yang dipromosikan di publik (bersifat INFORMASI —
 * BUKAN transaksi online): pulsa & paket data, token listrik, top up
 * e-wallet (DANA, GoPay, OVO, GrabPay, ShopeePay), BPJS, internet/TV
 * kabel, top up game, dll. Dibayar langsung di kios BUMDes / via WA petugas.
 */
class DigitalService extends Model
{
    protected $fillable = [
        'category', 'name', 'operators', 'description', 'price_note', 'is_active', 'urutan',
    ];

    protected $attributes = [
        'is_active' => true,
        'urutan' => 0,
    ];

    protected function casts(): array
    {
        return [
            'is_active' => 'boolean',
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

    public function scopeOrdered(Builder $query): Builder
    {
        return $query->orderBy('urutan')->orderBy('id');
    }
}
