<?php

namespace App\Models;

use App\Enums\ProductStatus;
use App\Models\Traits\GeneratesSlug;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\SoftDeletes;

/**
 * Produk/jasa yang ditampilkan di katalog publik.
 * BUKAN e-commerce: tidak ada keranjang/checkout/pembayaran.
 */
class Product extends Model
{
    use GeneratesSlug;
    use HasFactory;
    use SoftDeletes;

    protected $fillable = [
        'unit_id',
        'name',
        'slug',
        'description',
        'price',
        'price_note',
        'unit_measure',
        'image',
        'status',
        'sort_order',
    ];

    protected $casts = [
        'price' => 'decimal:2',
        'sort_order' => 'integer',
        'status' => ProductStatus::class,
    ];

    public function unit(): BelongsTo
    {
        return $this->belongsTo(Unit::class);
    }

    /** Hanya produk berstatus Tersedia/Habis yang tampil publik. Tidak Aktif => disembunyikan. */
    public function scopePublic(Builder $query): Builder
    {
        return $query->whereIn('status', [
            ProductStatus::Tersedia,
            ProductStatus::Habis,
        ]);
    }

    public function isPublic(): bool
    {
        return $this->status instanceof ProductStatus && $this->status->isPublic();
    }
}
