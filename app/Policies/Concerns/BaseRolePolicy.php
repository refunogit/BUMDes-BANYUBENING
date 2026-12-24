<?php

namespace App\Policies\Concerns;

use App\Enums\Role;
use App\Models\User;

/**
 * Helper otorisasi berbasis role (RBAC), bukan hanya menyembunyikan menu di UI.
 *
 * Kemampuan (AGENTS.md §3.2):
 * - Editor: kelola konten (berita, galeri, kelompok/unit/katalog) tapi TIDAK boleh
 *   menyetujui statistik & tidak mengelola pengguna/pengaturan/audit log.
 * - Admin: penuh (konten, statistik, persetujuan, pengaturan, pengguna, audit log).
 * - Direktur/Penyetuju: input statistik, menyetujui/menolak statistik, lihat statistik;
 *   konten lain "sesuai kebutuhan" (read-only secara default).
 */
trait BaseRolePolicy
{
    protected function hasRole(User $user, Role ...$roles): bool
    {
        return in_array($user->role, $roles, true);
    }

    protected function canManageContent(User $user): bool
    {
        return $this->hasRole($user, Role::Admin, Role::Editor);
    }

    protected function isAdmin(User $user): bool
    {
        return $this->hasRole($user, Role::Admin);
    }

    protected function isApprover(User $user): bool
    {
        return $this->hasRole($user, Role::Admin, Role::Director);
    }
}
