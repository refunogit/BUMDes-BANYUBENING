<?php

namespace App\Console\Commands;

use App\Enums\ProductStatus;
use App\Models\Post;
use App\Models\Product;
use App\Models\Unit;
use App\Models\UnitCategory;
use App\Services\StatisticService;
use App\Support\Profiler;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\DB;

/**
 * Profil pemakaian memori & waktu operasi kunci aplikasi.
 *
 * Contoh:
 *   php artisan bumdes:profile                 # 3 iterasi per operasi
 *   php artisan bumdes:profile --iterations=5
 *
 * Interpretasi (deteksi memory leak):
 * - Δ Memori = memory_end - memory_start per iterasi (setelah gc_collect_cycles).
 * - Trend dihitung dari iterasi ke-2 s/d terakhir (iterasi pertama dianggap warm-up).
 * - Trend positif yang terus tumbuh => indikasi leak / kumpulan data tak terbatas.
 *
 * Semua pengukuran juga masuk log channel `profiling` untuk analisis lanjutan.
 */
class ProfileCommand extends Command
{
    protected $signature = 'bumdes:profile
        {--iterations= : Jumlah iterasi per operasi (default dari config, disarankan >= 3)}';

    protected $description = 'Profil memori & waktu operasi kunci aplikasi (deteksi memory leak)';

    public function handle(): int
    {
        $iterations = (int) ($this->option('iterations') ?: config('profiling.command.iterations', 3));
        $iterations = max(1, $iterations);
        $thresholdMb = (float) config('profiling.command.leak_threshold_mb', 4);

        $this->components->info('Profil memori & waktu — '.config('app.name', 'BUMDes'));
        $this->line('PHP memory_limit: '.ini_get('memory_limit').' | Iterasi: '.$iterations.' | Ambang leak: '.$thresholdMb.' MB');
        $this->newLine();

        $rows = [];
        $summary = [];

        foreach ($this->cases() as $name => $fn) {
            $ends = [];
            $peaks = [];
            $durations = [];
            $queryCounts = [];

            for ($i = 1; $i <= $iterations; $i++) {
                Profiler::start($label = "{$name}#{$i}");
                DB::enableQueryLog();

                $fn();

                $queryCount = count(DB::getQueryLog());
                DB::disableQueryLog();
                DB::flushQueryLog();

                $result = Profiler::stop($label);

                $rows[] = [
                    $name,
                    $i,
                    $result['duration_ms'].' ms',
                    $result['memory_start_mb'].' MB',
                    $result['memory_end_mb'].' MB',
                    $result['memory_peak_mb'].' MB',
                    $queryCount,
                ];

                $ends[] = $result['memory_end_mb'];
                $peaks[] = $result['memory_peak_mb'];
                $durations[] = $result['duration_ms'];
                $queryCounts[] = $queryCount;
            }

            // Iterasi pertama = warm-up (autoload, cache kelas, dsb).
            $trend = count($ends) >= 3
                ? round($ends[count($ends) - 1] - $ends[1], 2)
                : null;

            $status = $trend === null
                ? 'n/a — tambah --iterations>=3'
                : ($trend > $thresholdMb ? '⚠ INDIKASI LEAK' : 'OK stabil');

            $summary[] = [
                $name,
                round(array_sum($durations) / count($durations), 1).' ms',
                max($peaks).' MB',
                $trend === null ? '—' : ($trend > 0 ? "+{$trend} MB" : "{$trend} MB"),
                (string) max($queryCounts),
                $status,
            ];
        }

        $this->table(['Operasi', 'Iter', 'Durasi', 'Mem Awal', 'Mem Akhir', 'Peak', 'Query'], $rows);
        $this->newLine();
        $this->table(['Operasi', 'Durasi (rata²)', 'Peak Maks', 'Trend Memori (i2..iN)', 'Query Maks', 'Status'], $summary);

        $leaky = collect($summary)->filter(fn ($row) => str_contains($row[5], 'LEAK'));
        if ($leaky->isNotEmpty()) {
            $this->components->warn('Operasi berikut menunjukkan pertumbuhan memori antar iterasi — periksa kumpulan data tak terbatas / referensi yang menempel: '.$leaky->pluck(0)->implode(', '));

            return self::FAILURE;
        }

        $this->components->info('Tidak ada indikasi memory leak pada operasi yang diuji.');

        return self::SUCCESS;
    }

    /** Operasi representatif (dataset besar = memori tinggi). */
    protected function cases(): array
    {
        return [
            'home-aggregate' => function () {
                $service = app(StatisticService::class);

                return [
                    $service->summary(),
                    $service->monthlySeries(null, (int) now()->year),
                    $service->unitComparison((int) now()->year),
                    $service->availableYears(),
                ];
            },

            'units-catalog' => function () {
                return UnitCategory::query()
                    ->where('is_active', true)
                    ->orderBy('sort_order')
                    ->with(['units' => fn ($q) => $q->where('is_active', true)->orderBy('sort_order')])
                    ->get();
            },

            'products-page' => function () {
                return Product::query()
                    ->public()
                    ->with('unit:id,name,slug')
                    ->orderBy('sort_order')
                    ->paginate(12);
            },

            'posts-page' => function () {
                return Post::query()->published()->latest('published_at')->paginate(9);
            },

            'sitemap-rows' => function () {
                // Pola cursor/lazy yang dipakai sitemap streaming (memori terkendali).
                $count = 0;
                Unit::query()->where('is_active', true)->lazy(500)->each(function () use (&$count) {
                    $count++;
                });
                Product::query()->where('status', ProductStatus::Tersedia->value)->lazy(500)->each(function () use (&$count) {
                    $count++;
                });
                Post::query()->published()->lazy(500)->each(function () use (&$count) {
                    $count++;
                });

                return $count;
            },
        ];
    }
}
