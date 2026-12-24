<?php

namespace App\Http\Controllers;

use App\Models\FinancialNote;
use App\Models\FinancialReport;
use App\Models\Setting;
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

        // Laporan keuangan (infografis animasi) — periode terbaru yang punya data.
        $financePeriods = FinancialReport::availablePeriods();
        $financePeriod = $financePeriods[0] ?? null;
        $financeRows = $financePeriod
            ? FinancialReport::query()->where('period', $financePeriod)->orderBy('report_type')->orderBy('urutan')->orderBy('id')->get()->groupBy('report_type')
            : collect();
        $financeNotes = $financePeriod
            ? FinancialNote::query()->where('period', $financePeriod)->orderBy('urutan')->orderBy('id')->get()
            : collect();

        return view('statistics.index', [
            'hasData' => $this->statistics->hasApprovedData(),
            'monthly' => $this->statistics->monthlySeries($unitId ?: null, $year),
            'summary' => $this->statistics->summary($year),
            'unitComparison' => $this->statistics->unitComparison($year),
            'years' => $this->statistics->availableYears(),
            'units' => Unit::query()->where('is_active', true)->orderBy('name')->get(['id', 'name']),
            'selectedUnit' => $unitId,
            'selectedYear' => $year,
            'financePeriod' => $financePeriod,
            'financeRows' => $financeRows,
            'financeNotes' => $financeNotes,
        ]);
    }


    /**
     * Unduh infografis laporan keuangan sebagai PDF (dialog cetak browser).
     * Publik — TAPI hanya aktif bila Super Admin menyalakan sakelar
     * `infographic_download_enabled` di Pengaturan. Bila OFF atau data
     * tidak ada: 404 (seakan route tidak pernah ada).
     */
    public function downloadPdf(Request $request): View
    {
        abort_unless(Setting::query()->where('key', 'infographic_download_enabled')->value('value') === '1', 404);

        $validated = $request->validate([
            'period' => ['nullable', 'regex:/^\d{4}-\d{2}$/'],
        ]);

        $periods = FinancialReport::availablePeriods();
        $period = $validated['period'] ?? null;
        if ($period === null || ! in_array($period, $periods, true)) {
            $period = $periods[0] ?? null;
        }
        abort_if($period === null, 404);

        return view('statistics.print', [
            'siteName' => (string) (Setting::query()->where('key', 'site_name')->value('value') ?: 'BUMDes'),
            'period' => $period,
            'rows' => FinancialReport::query()->where('period', $period)->orderBy('report_type')->orderBy('urutan')->orderBy('id')->get()->groupBy('report_type'),
            'notes' => FinancialNote::query()->where('period', $period)->orderBy('urutan')->orderBy('id')->get(),
        ]);
    }
}

