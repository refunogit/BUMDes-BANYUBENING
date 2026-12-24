<?php

namespace App\Policies;

use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

/** Modul ElectricityBill dikelola Super Admin (satu peran, keputusan pemilik produk). */
class ElectricityBillPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->isSuperAdmin($user);
    }

    public function create(User $user): bool
    {
        return $this->isSuperAdmin($user);
    }

    public function update(User $user): bool
    {
        return $this->isSuperAdmin($user);
    }

    public function delete(User $user): bool
    {
        return $this->isSuperAdmin($user);
    }
}
