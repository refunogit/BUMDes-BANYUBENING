<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;

/** Catatan atas laporan keuangan (kebijakan akuntansi, pos penting, informasi lain). */
class FinancialNote extends Model
{
    use HasFactory;

    protected $fillable = ['period', 'title', 'description', 'urutan'];

    protected $casts = ['urutan' => 'integer'];
}
