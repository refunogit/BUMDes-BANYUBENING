<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

/**
 * statistik_desa: angka pencapaian transparansi untuk Animated Counter.
 * Nilai ini adalah data yang WAJIB dikonfirmasi BUMDes (TODO) — bukan angka karangan.
 */
class VillageStatistic extends Model
{
    protected $table = 'statistik_desa';

    protected $fillable = ['label', 'nilai', 'urutan'];

    protected $casts = ['nilai' => 'integer', 'urutan' => 'integer'];
}
