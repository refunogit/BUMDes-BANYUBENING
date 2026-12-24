<?php

namespace App\Policies;

use App\Enums\Role;
use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

class AuditLogPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->hasRole($user, Role::Admin, Role::Director);
    }
}
