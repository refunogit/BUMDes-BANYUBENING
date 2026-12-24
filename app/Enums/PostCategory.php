<?php

namespace App\Enums;

enum PostCategory: string
{
    case News = 'berita';
    case Activity = 'kegiatan';
    case Announcement = 'pengumuman';

    public function label(): string
    {
        return match ($this) {
            self::News => 'Berita',
            self::Activity => 'Kegiatan',
            self::Announcement => 'Pengumuman',
        };
    }

    public function badgeClass(): string
    {
        return match ($this) {
            self::News => 'bg-sky-100 text-sky-800 ring-sky-600/20',
            self::Activity => 'bg-emerald-100 text-emerald-800 ring-emerald-600/20',
            self::Announcement => 'bg-amber-100 text-amber-800 ring-amber-600/20',
        };
    }
}
