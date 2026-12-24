<?php

namespace App\Services;

use App\Enums\StatisticPeriod;
use App\Enums\StatisticStatus;
use App\Models\BusinessStatistic;
use App\Models\Unit;
use Illuminate\Support\Collection;

/**
 * Agregasi statistik yang sudah approved (satu-satunya status yang
 * boleh tampil publik) untuk halaman infografis & teaser beranda.
 */
class StatisticService
{
    /** Ringkasan total omzet/pendapatan/laba per tahun (approved). */
    public function summary(?int $year = null): array
    {
        $year ??= now()->year;

        $rows = BusinessStatistic::query()
            ->approved()
            ->where('period_type', StatisticPeriod::Yearly->value)
            ->where('period', (string) $year)
            ->get();

        return [
            'year' => $year,
            'omzet' => (float) $rows->sum('omzet'),
            'revenue' => (float) $rows->sum('revenue'),
            'profit' => (float) $rows->sum('profit'),
        ];
    }

    /** Deret data bulanan (12 titik) untuk Chart.js pada tahun tertentu. */
    public function monthlySeries(?int $unitId, ?int $year): array
    {
        $year ??= now()->year;

        $query = BusinessStatistic::query()
            ->approved()
            ->where('period_type', StatisticPeriod::Monthly->value)
            ->where('period', 'like', $year.'-%');

        if ($unitId) {
            $query->where('unit_id', $unitId);
        }

        $rows = $query->get();

        $series = ['omzet' => array_fill(1, 12, 0.0), 'revenue' => array_fill(1, 12, 0.0), 'profit' => array_fill(1, 12, 0.0)];

        foreach ($rows as $row) {
            $month = (int) mb_substr((string) $row->period, 5, 2);
            if ($month < 1 || $month > 12) {
                continue;
            }
            $series['omzet'][$month] += (float) $row->omzet;
            $series['revenue'][$month] += (float) $row->revenue;
            $series['profit'][$month] += (float) $row->profit;
        }

        return ['year' => $year, 'series' => array_map('array_values', $series)];
    }

    /** Tahun-tahun yang memiliki statistik approved (untuk filter). */
    public function availableYears(): Collection
    {
        $monthly = BusinessStatistic::query()->approved()
            ->where('period_type', StatisticPeriod::Monthly->value)
            ->get(['period'])
            ->map(fn ($s) => (int) mb_substr((string) $s->period, 0, 4));
        $yearly = BusinessStatistic::query()->approved()
            ->where('period_type', StatisticPeriod::Yearly->value)
            ->get(['period'])
            ->map(fn ($s) => (int) $s->period);

        return $monthly->merge($yearly)->unique()->sortDesc()->values();
    }

    /** Perbandingan unit untuk satu tahun (chart batang). */
    public function unitComparison(?int $year): Collection
    {
        $year ??= now()->year;

        return BusinessStatistic::query()
            ->approved()
            ->where('period_type', StatisticPeriod::Yearly->value)
            ->where('period', (string) $year)
            ->with('unit')
            ->get()
            ->groupBy('unit_id')
            ->map(fn ($rows, $unitId) => [
                'unit' => $rows->first()->unit?->name ?? 'Unit #'.$unitId,
                'omzet' => (float) $rows->sum('omzet'),
                'revenue' => (float) $rows->sum('revenue'),
                'profit' => (float) $rows->sum('profit'),
            ])
            ->values();
    }

    /** Apakah ada statistik approved? Dipakai UI untuk menampilkan keadaan kosong. */
    public function hasApprovedData(): bool
    {
        return BusinessStatistic::query()->where('status', StatisticStatus::Approved->value)->exists();
    }
}
