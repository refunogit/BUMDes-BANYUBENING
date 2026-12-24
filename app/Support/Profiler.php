<?php

namespace App\Support;

use Illuminate\Support\Facades\Log;
use RuntimeException;

/**
 * Profiler memori & waktu ringan (tanpa paket eksternal).
 *
 * Pemakaian:
 *   Profiler::start('label');
 *   ... operasi ...
 *   $hasil = Profiler::stop('label');          // array: duration, memory start/end/peak/delta
 *
 *   // atau sekali jalan:
 *   $hasil = Profiler::measure('label', fn () => operasi());
 *
 * Setiap pengukuran otomatis ditulis ke log channel `profiling`
 * (storage/logs/profiling-YYYY-MM-DD.log) untuk analisis kecenderungan.
 *
 * Cara membaca (deteksi leak):
 * - memory_peak_mb tinggi (> limit rencana)  => operasi boros memori / kumpulan data besar.
 * - memory_delta_mb yang kembali ~0 setelah GC => normal.
 * - memory_end_mb terus NAIK antar eksekusi berulang => indikasi kuat memory leak.
 */
class Profiler
{
    /** @var array<string, array{start: float, memory: int}> */
    protected static array $running = [];

    public static function start(string $label): void
    {
        // Pisahkan "memori tertahan oleh GC" dari kebocoran sebenarnya.
        gc_collect_cycles();

        static::$running[$label] = [
            'start' => microtime(true),
            'memory' => memory_get_usage(true),
        ];
    }

    public static function stop(string $label, array $context = []): array
    {
        $run = static::$running[$label] ?? null;

        if ($run === null) {
            throw new RuntimeException("Profiler [{$label}] belum di-start().");
        }

        unset(static::$running[$label]);

        $memoryNow = memory_get_usage(true);

        $result = [
            'label' => $label,
            'duration_ms' => round((microtime(true) - $run['start']) * 1000, 2),
            'memory_start_mb' => round($run['memory'] / 1048576, 3),
            'memory_end_mb' => round($memoryNow / 1048576, 3),
            'memory_delta_mb' => round(($memoryNow - $run['memory']) / 1048576, 3),
            'memory_peak_mb' => round(memory_get_peak_usage(true) / 1048576, 3),
            'context' => $context,
        ];

        Log::channel('profiling')->info('PROFILER '.$label, $result);

        return $result;
    }

    /** Ukur sebuah operasi sekali jalan (start -> eksekusi -> stop). */
    public static function measure(string $label, callable $fn, array $context = []): mixed
    {
        static::start($label);

        $result = $fn();

        static::stop($label, $context);

        return $result;
    }
}
