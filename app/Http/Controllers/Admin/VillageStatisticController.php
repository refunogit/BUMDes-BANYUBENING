<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Http\Requests\VillageStatisticRequest;
use App\Models\AuditLog;
use App\Models\VillageStatistic;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * Kelola angka transparansi (statistik_desa) untuk Animated Counter.
 * Angka riil WAJIB dikonfirmasi BUMDes — jangan mengarang nilai.
 */
class VillageStatisticController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', VillageStatistic::class);

        return view('admin.village-statistics.index', [
            'statistics' => VillageStatistic::query()->orderBy('urutan')->orderBy('id')->get(),
        ]);
    }

    public function store(VillageStatisticRequest $request): RedirectResponse
    {
        $this->authorize('create', VillageStatistic::class);

        $statistic = VillageStatistic::query()->create($request->validated());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'village_statistic.created',
            'subject_type' => 'village_statistic',
            'subject_id' => $statistic->id,
            'description' => 'Menambah angka transparansi: '.$statistic->label.' = '.$statistic->nilai,
        ]);

        return redirect()->route('admin.village-statistics.index')->with('status', 'Angka transparansi berhasil ditambahkan.');
    }

    public function update(VillageStatisticRequest $request, VillageStatistic $villageStatistic): RedirectResponse
    {
        $this->authorize('update', VillageStatistic::class);

        $villageStatistic->update($request->validated());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'village_statistic.updated',
            'subject_type' => 'village_statistic',
            'subject_id' => $villageStatistic->id,
            'description' => 'Memperbarui angka transparansi: '.$villageStatistic->label.' = '.$villageStatistic->nilai,
        ]);

        return redirect()->route('admin.village-statistics.index')->with('status', 'Angka transparansi berhasil diperbarui.');
    }

    public function destroy(Request $request, VillageStatistic $villageStatistic): RedirectResponse
    {
        $this->authorize('delete', VillageStatistic::class);

        $villageStatistic->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'village_statistic.deleted',
            'subject_type' => 'village_statistic',
            'subject_id' => null,
            'description' => 'Menghapus angka transparansi: '.$villageStatistic->label,
        ]);

        return redirect()->route('admin.village-statistics.index')->with('status', 'Angka transparansi dihapus.');
    }
}
