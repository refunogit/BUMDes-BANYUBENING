<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\SoftDeletes;

/**
 * Dokumen publik (legalitas, AD/ART, laporan, dll).
 * Data legalitas belum dikonfirmasi => placeholder TODO: KONFIRMASI BUMDes.
 */
class Document extends Model
{
    use HasFactory;
    use SoftDeletes;

    protected $fillable = [
        'title',
        'description',
        'file',
        'type',
        'published_at',
        'is_public',
    ];

    protected $casts = [
        'published_at' => 'datetime',
        'is_public' => 'boolean',
    ];

    public function scopePublic(Builder $query): Builder
    {
        return $query->where('is_public', true);
    }
}
