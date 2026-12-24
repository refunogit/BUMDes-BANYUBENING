<?php

namespace App\Policies;

use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

class SettingPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->isAdmin($user);
    }

    public function update(User $user): bool
    {
        return $this->isAdmin($user);
    }
}
