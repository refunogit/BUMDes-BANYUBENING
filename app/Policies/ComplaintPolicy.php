<?php

namespace App\Policies;

use App\Enums\Role;
use App\Models\Complaint;
use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

class ComplaintPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->hasRole($user, Role::Admin, Role::Editor);
    }

    public function view(User $user, Complaint $complaint): bool
    {
        return $this->viewAny($user);
    }

    /** Ubah status & balas pengaduan: Admin & Editor. */
    public function update(User $user, Complaint $complaint): bool
    {
        return $this->viewAny($user);
    }

    public function delete(User $user, Complaint $complaint): bool
    {
        return $this->isAdmin($user);
    }
}
