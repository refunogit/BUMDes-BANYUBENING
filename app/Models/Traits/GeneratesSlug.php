<?php

namespace App\Models\Traits;

use Illuminate\Database\Eloquent\SoftDeletes;
use Illuminate\Support\Str;

/**
 * Trait ringan untuk membuat slug otomatis dari kolom sumber.
 * Menggantikan dependensi pihak ketiga agar instalasi tetap minimal.
 */
trait GeneratesSlug
{
    public static function bootGeneratesSlug(): void
    {
        static::creating(function ($model) {
            $model->generateSlug();
        });

        static::updating(function ($model) {
            if (empty($model->slug)) {
                $model->generateSlug();
            }
        });
    }

    protected function slugSourceColumn(): string
    {
        return 'name';
    }

    protected function slugColumn(): string
    {
        return 'slug';
    }

    protected function generateSlug(): void
    {
        $source = $this->{$this->slugSourceColumn()};
        if (empty($source)) {
            return;
        }

        $slug = Str::slug($source);
        $column = $this->slugColumn();

        if ($this->exists && $this->$column === $slug) {
            return;
        }

        $original = $slug;
        $i = 1;

        while ($this->slugExists($column, $slug)) {
            $slug = $original.'-'.$i++;
        }

        $this->$column = $slug;
    }

    protected function slugExists(string $column, string $slug): bool
    {
        $query = static::where($column, $slug);

        if ($this->exists) {
            $query->where('id', '!=', $this->id);
        }

        if (in_array(SoftDeletes::class, class_uses_recursive(static::class), true)) {
            $query->withTrashed();
        }

        return $query->exists();
    }
}
