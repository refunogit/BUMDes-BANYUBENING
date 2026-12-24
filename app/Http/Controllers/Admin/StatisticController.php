<?php

namespace App\Http\Controllers\Admin;

use App\Enums\StatisticPeriod;
use App\Enums\StatisticStatus;
use App\Http\Controllers\Controller;
use App\Http\Requests\StatisticRequest;
use App\Models\AuditLog;
use App\Models\BusinessStatistic;
use App\Models\StatisticApproval;
use App\Models\Unit;
use Illuminate\Auth\Access\AuthorizationException;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;
use Illuminate\View\View;

/**
 * Workflow statistik (PRD/AGENTS §4-5):
 *   draft -> submitted -> approved | rejected
 * - Hanya "approved" yang tampil di website publik.
 * - Menyetujui/menolak: Admin & Direktur; Editor tidak boleh (termasuk miliknya).
 * - Data approved yang diubah menghasilkan versi baru (berversi) + snapshot
 *   pada statistic_approvals, tercatat di audit log.
 */
class StatisticController extends Controller
{
    public function index(Request $request): View
    {
        $statistics = BusinessStatistic::query()
            ->with(['unit:id,name,slug', 'submittedBy:id,name', 'approvedBy:id,name'])
            ->when($request->filled('status'), fn ($q) => $q->where('status', $request->string('status')))
            ->when($request->filled('unit'), fn ($q) => $q->where('unit_id', $request->integer('unit')))
            ->when($request->filled('period_type'), fn ($q) => $q->where('period_type', $request->string('period_type')))
            ->orderByDesc('period')
            ->orderBy('unit_id')
            ->orderByDesc('version')
            ->paginate(15)
            ->withQueryString();

        return view('admin.statistics.index', [
            'statistics' => $statistics,
            'units' => Unit::query()->orderBy('name')->get(['id', 'name']),
            'statuses' => StatisticStatus::cases(),
        ]);
    }

    public function create(Request $request): View
    {
        return view('admin.statistics.form', [
            'statistic' => new BusinessStatistic([
                'period_type' => StatisticPeriod::Monthly->value,
                'period' => now()->format('Y-m'),
            ]),
            'units' => Unit::query()->where('is_active', true)->orderBy('name')->get(['id', 'name']),
        ]);
    }

    public function store(StatisticRequest $request): RedirectResponse
    {
        $validated = $request->validated();

        $lastVersion = BusinessStatistic::query()
            ->where('unit_id', $validated['unit_id'])
            ->where('period_type', $validated['period_type'])
            ->where('period', $validated['period'])
            ->max('version') ?? 0;

        if (BusinessStatistic::query()
            ->where('unit_id', $validated['unit_id'])
            ->where('period_type', $validated['period_type'])
            ->where('period', $validated['period'])
            ->where('version', $lastVersion)
            ->whereIn('status', [StatisticStatus::Draft->value, StatisticStatus::Submitted->value])
            ->exists()) {
            return redirect()->back()->withErrors('Sudah ada statistik pada periode tersebut yang masih draft/menunggu persetujuan.');
        }

        $statistic = BusinessStatistic::query()->create([
            ...$validated,
            'status' => StatisticStatus::Draft->value,
            'version' => $lastVersion + 1,
            'submitted_by' => null,
        ]);

        $this->logApproval($statistic, 'created', 'Statistik dibuat.', $request->user()->id);

        return redirect()->route('admin.statistics.edit', $statistic)->with('status', 'Statistik berhasil dibuat sebagai draft.');
    }

    public function show(Request $request, BusinessStatistic $statistic): View
    {
        return view('admin.statistics.show', [
            'statistic' => $statistic->load(['unit', 'submittedBy:id,name', 'approvedBy:id,name', 'approvals.approver:id,name']),
        ]);
    }

    public function edit(Request $request, BusinessStatistic $statistic): View
    {
        return view('admin.statistics.form', [
            'statistic' => $statistic,
            'units' => Unit::query()->where('is_active', true)->orderBy('name')->get(['id', 'name']),
        ]);
    }

    /**
     * Update: pada draft/rejected/submitted nilai diubah langsung;
     * pada approved, perubahan membuat versi baru (draft).
     */
    public function update(StatisticRequest $request, BusinessStatistic $statistic): RedirectResponse
    {
        $validated = $request->validated();

        if ($statistic->status === StatisticStatus::Approved) {
            $new = BusinessStatistic::query()->create([
                ...$validated,
                'status' => StatisticStatus::Draft->value,
                'version' => $statistic->version + 1,
            ]);

            $this->logApproval($new, 'updated', 'Versi baru dibuat dari versi approved #'.$statistic->version.' (perubahan menunggu persetujuan ulang).', $request->user()->id);

            return redirect()->route('admin.statistics.edit', $new)
                ->with('status', 'Versi baru (v'.($statistic->version + 1).') dibuat sebagai draft. Versi lama tetap tampil publik sampai versi baru disetujui.');
        }

        $statistic->update($validated + ['rejection_reason' => null]);

        $this->logApproval($statistic, 'updated', 'Statistik diperbarui.', $request->user()->id);

        return redirect()->route('admin.statistics.edit', $statistic)->with('status', 'Statistik berhasil diperbarui.');
    }

    /** Ajukan untuk persetujuan (draft/rejected -> submitted). */
    public function submit(Request $request, BusinessStatistic $statistic): RedirectResponse
    {
        $this->authorize('submit', $statistic);

        $statistic->update([
            'status' => StatisticStatus::Submitted->value,
            'submitted_by' => $request->user()->id,
            'submitted_at' => now(),
        ]);

        $this->logApproval($statistic, 'submitted', 'Diajukan untuk persetujuan.', $request->user()->id);

        return redirect()->route('admin.statistics.index')->with('status', 'Statistik diajukan untuk persetujuan.');
    }

    /** Setujui: submitted -> approved (menyingkirkan versi approved lama). */
    public function approve(Request $request, BusinessStatistic $statistic): RedirectResponse
    {
        $this->authorize('approve', $statistic);

        $validated = $request->validate([
            'reason' => ['nullable', 'string', 'max:500'],
        ]);

        $previousApproved = BusinessStatistic::query()
            ->approved()
            ->where('id', '!=', $statistic->id)
            ->where('unit_id', $statistic->unit_id)
            ->where('period_type', $statistic->period_type)
            ->where('period', $statistic->period)
            ->get();

        $statistic->update([
            'status' => StatisticStatus::Approved->value,
            'approved_by' => $request->user()->id,
            'approved_at' => now(),
            'rejection_reason' => null,
        ]);

        // Versi lama yang sudah approved diturunkan (soft delete) supaya
        // hanya satu versi tampil publik; riwayatnya tetap ada di approvals.
        foreach ($previousApproved as $old) {
            $old->delete();
        }

        $this->logApproval($statistic, 'approved', $validated['reason'] ?? 'Statistik disetujui.', $request->user()->id, $statistic->getAttributes());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'statistic.approved',
            'subject_type' => 'business_statistic',
            'subject_id' => $statistic->id,
            'description' => 'Menyetujui statistik '.$statistic->unit?->name.' periode '.$statistic->period.' (v'.$statistic->version.').',
        ]);

        return redirect()->route('admin.statistics.index')->with('status', 'Statistik disetujui dan kini tampil di website publik.');
    }

    /** Tolak: submitted -> rejected dengan alasan wajib. */
    public function reject(Request $request, BusinessStatistic $statistic): RedirectResponse
    {
        $this->authorize('reject', $statistic);

        $validated = $request->validate([
            'reason' => ['required', 'string', 'min:5', 'max:500'],
        ], [
            'reason.required' => 'Alasan penolakan wajib diisi.',
        ]);

        $statistic->update(['status' => StatisticStatus::Rejected->value, 'rejection_reason' => $validated['reason']]);

        $this->logApproval($statistic, 'rejected', $validated['reason'], $request->user()->id);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'statistic.rejected',
            'subject_type' => 'business_statistic',
            'subject_id' => $statistic->id,
            'description' => 'Menolak statistik '.$statistic->unit?->name.' periode '.$statistic->period.'.',
        ]);

        return redirect()->route('admin.statistics.index')->with('status', 'Statistik ditolak.');
    }

    public function destroy(Request $request, BusinessStatistic $statistic): RedirectResponse
    {
        $statistic->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'statistic.deleted',
            'subject_type' => 'business_statistic',
            'subject_id' => $statistic->id,
            'description' => 'Menghapus statistik periode '.$statistic->period.'.',
        ]);

        return redirect()->route('admin.statistics.index')->with('status', 'Statistik dihapus.');
    }

    private function logApproval(BusinessStatistic $statistic, string $action, string $reason, ?int $userId, ?array $snapshot = null): void
    {
        StatisticApproval::query()->create([
            'business_statistic_id' => $statistic->id,
            'approver_id' => $userId,
            'action' => $action,
            'reason' => $reason,
            'from_status' => $statistic->getOriginal('status'),
            'to_status' => $statistic->status,
            'snapshot' => $snapshot ?? $statistic->only(['unit_id', 'period_type', 'period', 'omzet', 'revenue', 'profit', 'version']),
        ]);
    }
}
