<?php

namespace App\Enums;

enum FinancialReportType: string
{
    case LabaRugi = 'laba_rugi';
    case ArusKas = 'arus_kas';
    case Neraca = 'neraca';
    case PerubahanModal = 'perubahan_modal';

    public function label(): string
    {
        return match ($this) {
            self::LabaRugi => 'Laporan Laba Rugi',
            self::ArusKas => 'Laporan Arus Kas',
            self::Neraca => 'Neraca (Posisi Keuangan)',
            self::PerubahanModal => 'Laporan Perubahan Modal',
        };
    }

    public function shortLabel(): string
    {
        return match ($this) {
            self::LabaRugi => 'Laba Rugi',
            self::ArusKas => 'Arus Kas',
            self::Neraca => 'Neraca',
            self::PerubahanModal => 'Perubahan Modal',
        };
    }

    public static function cases_values(): array
    {
        return array_column(self::cases(), 'value');
    }
}
