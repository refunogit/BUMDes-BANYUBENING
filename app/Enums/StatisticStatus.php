<?php

namespace App\Enums;

enum StatisticStatus: string
{
    case Draft = 'draft';
    case Submitted = 'submitted';
    case Approved = 'approved';
    case Rejected = 'rejected';
    case Withdrawn = 'withdrawn';

    public function label(): string
    {
        return match ($this) {
            self::Draft => 'Draft',
            self::Submitted => 'Diajukan',
            self::Approved => 'Disetujui',
            self::Rejected => 'Ditolak',
            self::Withdrawn => 'Ditarik',
        };
    }

    public function isPublic(): bool
    {
        return $this === self::Approved;
    }

    public function badgeClass(): string
    {
        return match ($this) {
            self::Draft => 'bg-gray-100 text-gray-600 ring-gray-500/20',
            self::Submitted => 'bg-sky-100 text-sky-800 ring-sky-600/20',
            self::Approved => 'bg-emerald-100 text-emerald-800 ring-emerald-600/20',
            self::Rejected => 'bg-rose-100 text-rose-800 ring-rose-600/20',
            self::Withdrawn => 'bg-amber-100 text-amber-800 ring-amber-600/20',
        };
    }
}
