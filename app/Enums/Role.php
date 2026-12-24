<?php

namespace App\Enums;

enum Role: string
{
    /** Editor: kelola konten & input statistik, tidak boleh menyetujui statistiknya sendiri. */
    case Editor = 'editor';

    /** Admin: akses penuh termasuk menyetujui statistik & kelola pengguna. */
    case Admin = 'admin';

    /** Direktur-Penyetuju: berwenang menyetujui/menolak statistik. */
    case Director = 'director';

    public function label(): string
    {
        return match ($this) {
            self::Editor => 'Editor',
            self::Admin => 'Admin',
            self::Director => 'Direktur-Penyetuju',
        };
    }

    /** Role yang berwenang login ke dashboard/admin. */
    public static function authenticatedRoles(): array
    {
        return [self::Editor, self::Admin, self::Director];
    }

    public function canApproveStatistics(): bool
    {
        return in_array($this, [self::Admin, self::Director], true);
    }

    public function isAdmin(): bool
    {
        return $this === self::Admin;
    }
}
