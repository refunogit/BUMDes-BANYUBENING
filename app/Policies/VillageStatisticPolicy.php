<?php

namespace App\Policies;

use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

/** Angka transparansi (statistik_desa) dikelola Admin saja. */
class VillageStatisticPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->isAdmin($user);
    }

    public function create(User $user): bool
    {
        return $this->isAdmin($user);
    }

    public function update(User $user): bool
    {
        return $this->isAdmin($user);
    }

    public function delete(User $user): bool
    {
        return $this->isAdmin($user);
    }
}
