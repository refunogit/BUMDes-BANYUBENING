<?php

namespace App\Http\Controllers;

use App\Models\Unit;
use App\Services\StatisticService;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * Halaman infografis publik: hanya statistik approved (workflow persetujuan),
 * dengan filter unit usaha & periode. Data angka riil hanya muncul setelah
 * admin/direktur menyetujui statistik dari panel admin.
 */
class StatisticController extends Controller
{
    public function __construct(private readonly StatisticService $statistics) {}

    public function index(Request $request): View
    {
        $validated = $request->validate([
            'unit' => ['nullable', 'integer', 'exists:units,id'],
            'tahun' => ['nullable', 'integer', 'min:2000', 'max:'.(now()->year + 1)],
        ]);

        $unitId = (int) ($validated['unit'] ?? 0);
        $year = (int) ($validated['tahun'] ?? now()->year);

        return view('statistics.index', [
            'hasData' => $this->statistics->hasApprovedData(),
            'monthly' => $this->statistics->monthlySeries($unitId ?: null, $year),
            'summary' => $this->statistics->summary($year),
            'unitComparison' => $this->statistics->unitComparison($year),
            'years' => $this->statistics->availableYears(),
            'units' => Unit::query()->where('is_active', true)->orderBy('name')->get(['id', 'name']),
            'selectedUnit' => $unitId,
            'selectedYear' => $year,
        ]);
    }
}
