<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;

/**
 * Penghitung kunjungan harian sederhana (opsional, anonim).
 * Digunakan untuk statistik pengunjung internal, bukan data pelanggan.
 */
class DailyVisit extends Model
{
    use HasFactory;

    protected $fillable = [
        'visit_date',
        'path',
        'visits',
    ];

    protected $casts = [
        'visit_date' => 'date',
        'visits' => 'integer',
    ];
}
