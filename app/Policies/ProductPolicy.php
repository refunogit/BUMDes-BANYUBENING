<?php

namespace App\Policies;

use App\Models\Product;
use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

class ProductPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->canManageContent($user) || $this->isAdmin($user);
    }

    public function view(User $user, Product $product): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->canManageContent($user);
    }

    public function update(User $user, Product $product): bool
    {
        return $this->canManageContent($user);
    }

    public function delete(User $user, Product $product): bool
    {
        return $this->isAdmin($user);
    }
}
