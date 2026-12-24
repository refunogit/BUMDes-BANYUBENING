<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\AuditLog;
use Illuminate\Http\Request;
use Illuminate\Support\Carbon;
use Illuminate\View\View;

class AuditLogController extends Controller
{
    /** Kelompok aksi untuk filter & pemantauan anomali keamanan (BSSN). */
    protected const GROUPS = [
        'semua' => [],
        'login' => ['login', 'login.failed', 'logout'],
        'login-gagal' => ['login.failed'],
        'pengguna' => ['user.created', 'user.updated', 'user.deleted', 'user.deactivated', 'profile.updated'],
        'statistik' => ['statistic.created', 'statistic.updated', 'statistic.deleted', 'statistic.submitted', 'statistic.approved', 'statistic.rejected'],
        'konten' => ['post.', 'unit.', 'unit-category.', 'product.', 'gallery.', 'document.', 'staff.', 'faq.', 'village-statistic.', 'complaint.', 'setting.'],
    ];

    public function index(Request $request): View
    {
        $this->authorize('viewAny', AuditLog::class);

        $group = $request->string('kelompok', 'semua')->toString();
        $actions = self::GROUPS[$group] ?? self::GROUPS['semua'];

        $logs = AuditLog::query()
            ->with('user:id,name,email')
            ->when($actions !== [], fn ($q) => $q->where(function ($qq) use ($actions) {
                $exact = array_filter($actions, fn ($a) => ! str_ends_with($a, '.'));
                $prefixes = array_filter($actions, fn ($a) => str_ends_with($a, '.'));

                $qq->whereIn('action', $exact);
                foreach ($prefixes as $prefix) {
                    $qq->orWhere('action', 'like', $prefix.'%');
                }
            }))
            ->when($request->filled('q'), fn ($q) => $q->where('action', 'like', '%'.$request->string('q').'%')->orWhere('description', 'like', '%'.$request->string('q').'%'))
            ->when($request->filled('user'), fn ($q) => $q->where('user_id', $request->integer('user')))
            ->latest('created_at')
            ->paginate(20)
            ->withQueryString();

        // BSSN — Pemantauan Anomali Berkala: ringkasan percobaan login gagal.
        $failed24h = AuditLog::query()
            ->where('action', 'login.failed')
            ->where('created_at', '>=', now()->subDay())
            ->count();

        $suspiciousIps = AuditLog::query()
            ->selectRaw('ip_address, count(*) as total, max(created_at) as last_at')
            ->where('action', 'login.failed')
            ->where('created_at', '>=', now()->subDays(7))
            ->whereNotNull('ip_address')
            ->groupBy('ip_address')
            ->orderByDesc('total')
            ->limit(5)
            ->get();

        $successfulLogins7d = AuditLog::query()
            ->where('action', 'login')
            ->where('created_at', '>=', now()->subDays(7))
            ->count();

        return view('admin.audit-logs.index', [
            'logs' => $logs,
            'group' => $group,
            'groups' => array_keys(self::GROUPS),
            'failed24h' => $failed24h,
            'suspiciousIps' => $suspiciousIps,
            'successfulLogins7d' => $successfulLogins7d,
            'inspectedAt' => Carbon::now(),
        ]);
    }
}
