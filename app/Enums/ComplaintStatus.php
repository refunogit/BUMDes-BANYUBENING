<?php

namespace App\Enums;

enum ComplaintStatus: string
{
    case Pending = 'menunggu';
    case Processing = 'diproses';
    case Completed = 'selesai';

    public function label(): string
    {
        return match ($this) {
            self::Pending => 'Menunggu',
            self::Processing => 'Sedang Diproses',
            self::Completed => 'Selesai',
        };
    }

    public function badgeClass(): string
    {
        return match ($this) {
            self::Pending => 'bg-amber-100 text-amber-800 ring-amber-600/20',
            self::Processing => 'bg-sky-100 text-sky-800 ring-sky-600/20',
            self::Completed => 'bg-emerald-100 text-emerald-800 ring-emerald-600/20',
        };
    }
}
