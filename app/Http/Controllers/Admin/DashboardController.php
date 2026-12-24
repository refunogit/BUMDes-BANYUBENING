<?php

namespace App\Http\Controllers\Admin;

use App\Enums\ComplaintStatus;
use App\Enums\StatisticStatus;
use App\Models\AuditLog;
use App\Models\BusinessStatistic;
use App\Models\Complaint;
use App\Models\Message;
use App\Models\Post;
use App\Models\Product;
use App\Models\Unit;
use App\Support\PhpLifecycle;
use Illuminate\Http\Request;
use Illuminate\View\View;

class DashboardController extends Controller
{
    public function index(Request $request): View
    {
        return view('admin.dashboard', [
            'totalUnits' => Unit::query()->count(),
            'totalProducts' => Product::query()->count(),
            'totalPosts' => Post::query()->count(),
            'publishedPosts' => Post::query()->where('status', 'published')->count(),
            'unreadMessages' => Message::query()->whereNull('read_at')->count(),
            'pendingStatistics' => BusinessStatistic::query()->where('status', StatisticStatus::Submitted->value)->count(),
            'draftStatistics' => BusinessStatistic::query()->where('status', StatisticStatus::Draft->value)->count(),
            'pendingComplaints' => Complaint::query()->where('status', ComplaintStatus::Pending->value)->count(),
            'recentStatistics' => BusinessStatistic::query()->latest()->limit(5)->with('unit')->get(),
            'recentActivity' => AuditLog::query()->latest('created_at')->limit(6)->with('user:id,name')->get(),
            'recentMessages' => Message::query()->latest()->limit(5)->get(['id', 'name', 'subject', 'read_at', 'created_at']),
            // BSSN: indikator siklus hidup versi PHP server.
            'phpLifecycle' => PhpLifecycle::forCurrentVersion(),
            // Kalender otomatis tema hari besar.
            'season' => app(\App\Services\SeasonalThemeService::class)->current(),
        ]);
    }
}
