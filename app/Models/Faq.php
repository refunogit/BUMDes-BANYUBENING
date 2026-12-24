<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

/**
 * layanan_faq: pertanyaan & jawaban seputar layanan BUMDes
 * (ditampilkan sebagai smooth accordion di halaman Layanan).
 */
class Faq extends Model
{
    protected $table = 'layanan_faq';

    protected $fillable = ['pertanyaan', 'jawaban', 'urutan'];

    protected $casts = ['urutan' => 'integer'];
}
