<?php

namespace App\Policies\Concerns;

use App\Enums\Role;
use App\Models\User;

/**
 * Helper otorisasi berbasis role (RBAC).
 *
 * Keputusan pemilik produk (24 Desember 2026): HANYA ADA SATU PERAN,
 * yaitu "superadmin" dengan akses penuh ke seluruh pengaturan dashboard.
 * Semua kemampuan diarahkan ke peran tunggal ini; struktur helper tetap
 * dipertahankan agar mudah diperluas bila kelak peran lain ditambahkan.
 */
trait BaseRolePolicy
{
    protected function hasRole(User $user, Role ...$roles): bool
    {
        return in_array($user->role, $roles, true);
    }

    protected function canManageContent(User $user): bool
    {
        return $this->isSuperAdmin($user);
    }

    protected function isAdmin(User $user): bool
    {
        return $this->isSuperAdmin($user);
    }

    protected function isApprover(User $user): bool
    {
        return $this->isSuperAdmin($user);
    }

    protected function isSuperAdmin(User $user): bool
    {
        return $user->role === Role::SuperAdmin;
    }
}
