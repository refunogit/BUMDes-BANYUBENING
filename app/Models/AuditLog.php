<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * Log audit: login, persetujuan statistik, perubahan penting, penghapusan.
 */
class AuditLog extends Model
{
    use HasFactory;

    public $timestamps = false;

    protected $fillable = [
        'user_id',
        'action',
        'subject_type',
        'subject_id',
        'description',
        'payload',
        'ip_address',
        'user_agent',
        'created_at',
    ];

    protected $casts = [
        'payload' => 'array',
        'created_at' => 'datetime',
    ];

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class, 'user_id');
    }

    public static function record(array $data): self
    {
        $data['created_at'] = $data['created_at'] ?? now();
        $data['ip_address'] = $data['ip_address'] ?? request()?->ip();
        $data['user_agent'] = $data['user_agent'] ?? request()?->userAgent();

        return static::create($data);
    }
}
