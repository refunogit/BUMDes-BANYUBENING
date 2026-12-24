<?php

namespace App\Models;

use App\Enums\Role;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

/**
 * Pengguna yang berhak login ke dashboard admin.
 * Peran (role): editor | admin | director (Direktur-Penyetuju).
 */
class User extends Authenticatable
{
    use HasFactory;
    use Notifiable;

    protected $fillable = [
        'name',
        'username',
        'email',
        'password',
        'role',
        'is_active',
        'last_login_at',
        'last_login_ip',
    ];

    protected $hidden = [
        'password',
        'remember_token',
    ];

    protected function casts(): array
    {
        return [
            'email_verified_at' => 'datetime',
            'password' => 'hashed',
            'is_active' => 'boolean',
            'role' => Role::class,
            'last_login_at' => 'datetime',
        ];
    }

    public function roleLabel(): string
    {
        return $this->role->label();
    }

    public function isActive(): bool
    {
        return (bool) $this->is_active;
    }

    public function isAdmin(): bool
    {
        return $this->role === Role::Admin;
    }

    public function isEditor(): bool
    {
        return $this->role === Role::Editor;
    }

    public function isDirector(): bool
    {
        return $this->role === Role::Director;
    }

    public function canApproveStatistics(): bool
    {
        return $this->role instanceof Role && $this->role->canApproveStatistics();
    }

    /** Statistik yang diinput/diajukan oleh user ini. */
    public function submittedStatistics(): HasMany
    {
        return $this->hasMany(BusinessStatistic::class, 'submitted_by');
    }

    /** Persetujuan statistik yang dilakukan oleh user ini. */
    public function approvals(): HasMany
    {
        return $this->hasMany(StatisticApproval::class, 'approver_id');
    }

    public function auditLogs(): HasMany
    {
        return $this->hasMany(AuditLog::class, 'user_id');
    }
}
