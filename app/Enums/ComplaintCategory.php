<?php

namespace App\Enums;

enum ComplaintCategory: string
{
    case LayananUnitUsaha = 'layanan_unit_usaha';
    case InfrastrukturDesa = 'infrastruktur_desa';
    case SaranAspirasi = 'saran_aspirasi';
    case Lainnya = 'lainnya';

    public function label(): string
    {
        return match ($this) {
            self::LayananUnitUsaha => 'Layanan Unit Usaha',
            self::InfrastrukturDesa => 'Infrastruktur Desa',
            self::SaranAspirasi => 'Saran & Aspirasi',
            self::Lainnya => 'Lainnya',
        };
    }
}
