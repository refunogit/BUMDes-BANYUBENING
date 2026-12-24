<?php

namespace App\Models;

use App\Enums\Role;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

/**
 * Pengguna yang berhak login ke dashboard admin.
 * Peran (role): hanya "superadmin" (keputusan pemilik produk 24 Des 2026).
 * password_changed_at null = masih memakai sandi bawaan -> wajib diganti
 * saat login pertama (middleware password.changed).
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
        'password_changed_at',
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
            'password_changed_at' => 'datetime',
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
        return $this->role === Role::SuperAdmin;
    }

    /** Alias semantik peran tunggal. */
    public function isSuperAdmin(): bool
    {
        return $this->isAdmin();
    }

    public function canApproveStatistics(): bool
    {
        return $this->isAdmin();
    }

    /** Belum pernah mengganti sandi bawaan -> wajib ganti sebelum lanjut. */
    public function mustChangePassword(): bool
    {
        return $this->password_changed_at === null;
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
