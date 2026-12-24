<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;

/**
 * Penyimpanan pengaturan situs (key-value).
 * Digunakan untuk data yang belum dikonfirmasi BUMDes (TODO: KONFIRMASI BUMDes)
 * maupun konfigurasi tampilan.
 */
class Setting extends Model
{
    use HasFactory;

    protected $fillable = [
        'group',
        'key',
        'value',
        'label',
        'type',
        'is_public',
    ];

    protected $casts = [
        'is_public' => 'boolean',
    ];

    /** Ambil satu nilai pengaturan; kolom value bertipe JSON. */
    public static function get(string $key, $default = null)
    {
        $setting = static::query()->where('key', $key)->first();

        return $setting ? $setting->value : $default;
    }
}
