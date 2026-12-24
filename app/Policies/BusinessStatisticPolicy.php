<?php

namespace App\Policies;

use App\Enums\Role;
use App\Enums\StatisticStatus;
use App\Models\BusinessStatistic;
use App\Models\User;
use App\Policies\Concerns\BaseRolePolicy;

class BusinessStatisticPolicy
{
    use BaseRolePolicy;

    public function viewAny(User $user): bool
    {
        return $this->hasRole($user, Role::Admin, Role::Editor, Role::Director);
    }

    public function view(User $user, BusinessStatistic $statistic): bool
    {
        return $this->viewAny($user);
    }

    /** Editor, Admin, dan Direktur dapat menginput statistik. */
    public function create(User $user): bool
    {
        return $this->hasRole($user, Role::Admin, Role::Editor, Role::Director);
    }

    public function update(User $user, BusinessStatistic $statistic): bool
    {
        if ($statistic->status === StatisticStatus::Approved) {
            return $this->isAdmin($user);
        }

        return $this->create($user);
    }

    public function delete(User $user, BusinessStatistic $statistic): bool
    {
        return $this->isAdmin($user);
    }

    /** Menyetujui/menolak statistik: Admin & Direktur, hanya dari status submitted. */
    public function approve(User $user, BusinessStatistic $statistic): bool
    {
        return $this->isApprover($user)
            && $statistic->status === StatisticStatus::Submitted;
    }

    public function reject(User $user, BusinessStatistic $statistic): bool
    {
        return $this->isApprover($user)
            && $statistic->status === StatisticStatus::Submitted;
    }

    public function submit(User $user, BusinessStatistic $statistic): bool
    {
        return $this->create($user)
            && $statistic->status === StatisticStatus::Draft;
    }
}
