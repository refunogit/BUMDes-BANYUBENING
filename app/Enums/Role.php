<?php

namespace App\Enums;

enum Role: string
{
    /**
     * Satu-satunya peran (keputusan pemilik produk 24 Desember 2026):
     * seluruh pengelolaan dashboard dilakukan oleh Super Admin.
     * Kolom users.role tetap ada agar mudah ditambahkan peran lain di masa depan.
     */
    case SuperAdmin = 'superadmin';

    public function label(): string
    {
        return match ($this) {
            self::SuperAdmin => 'Super Admin',
        };
    }

    /** Role yang berwenang login ke dashboard/admin. */
    public static function authenticatedRoles(): array
    {
        return [self::SuperAdmin];
    }

    public function canApproveStatistics(): bool
    {
        return $this === self::SuperAdmin;
    }

    public function isAdmin(): bool
    {
        return $this === self::SuperAdmin;
    }
}
