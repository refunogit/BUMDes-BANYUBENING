<?php

namespace App\Policies;

use App\Models\Post;
use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

class PostPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->canManageContent($user) || $this->isAdmin($user);
    }

    public function view(User $user, Post $post): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->canManageContent($user);
    }

    public function update(User $user, Post $post): bool
    {
        return $this->canManageContent($user);
    }

    public function delete(User $user, Post $post): bool
    {
        return $this->canManageContent($user);
    }

    /** Publikasi konten hanya oleh Admin (Editor mengajukan via draft). */
    public function publish(User $user, Post $post): bool
    {
        return $this->isAdmin($user);
    }
}
