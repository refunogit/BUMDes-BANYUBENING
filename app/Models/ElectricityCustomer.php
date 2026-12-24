<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

/**
 * Pelanggan listrik desa: nama + ID pelanggan disimpan sekali dan dipakai
 * ulang tiap bulan (admin tidak mengetik ulang). Data sensitif warga
 * dibatasi hanya kolom ini; tagihan bulanan direset otomatis.
 */
class ElectricityCustomer extends Model
{
    use HasFactory;

    protected $fillable = ['customer_code', 'name', 'tariff', 'is_active'];

    protected $casts = ['is_active' => 'boolean'];

    public function bills(): HasMany
    {
        return $this->hasMany(ElectricityBill::class);
    }

    /** Tagihan bulan berjalan (atau periode tertentu). */
    public function billFor(?string $period = null): ?ElectricityBill
    {
        return $this->bills()->where('period', $period ?? now()->format('Y-m'))->first();
    }
}
