<?php

namespace App\Enums;

enum ProductStatus: string
{
    case Tersedia = 'tersedia';
    case Habis = 'habis';
    case TidakAktif = 'tidak_aktif';

    public function label(): string
    {
        return match ($this) {
            self::Tersedia => 'Tersedia',
            self::Habis => 'Habis',
            self::TidakAktif => 'Tidak Aktif',
        };
    }

    /** Status yang ditampilkan di katalog publik. Tidak Aktif => disembunyikan. */
    public function isPublic(): bool
    {
        return $this !== self::TidakAktif;
    }

    public function badgeClass(): string
    {
        return match ($this) {
            self::Tersedia => 'bg-emerald-100 text-emerald-800 ring-emerald-600/20',
            self::Habis => 'bg-amber-100 text-amber-800 ring-amber-600/20',
            self::TidakAktif => 'bg-gray-100 text-gray-600 ring-gray-500/20',
        };
    }
}
