<?php

namespace App\Policies;

use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

class GalleryAlbumPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->canManageContent($user) || $this->isAdmin($user);
    }

    public function view(User $user): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->canManageContent($user);
    }

    public function update(User $user): bool
    {
        return $this->canManageContent($user);
    }

    public function delete(User $user): bool
    {
        return $this->canManageContent($user);
    }
}
