<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;
use Symfony\Component\HttpFoundation\Response;

/**
 * Profiling per-request (opsional, aktif via PROFILE_REQUESTS=true).
 *
 * Mencatat per request: durasi, peak memori, delta memori, jumlah query &
 * total waktu query — ke log channel `profiling`. Request yang melampaui
 * ambang batas (config/profiling.php) dicatat dengan level WARNING sehingga
 * mudah disaring untuk diagnosa halaman lambat / boros memori / N+1 query.
 *
 * Bila PROFILE_HEADERS=true, ditambahkan header debug X-Debug-* pada respons.
 */
class ProfileRequest
{
    protected static bool $listening = false;
    protected static int $queryCount = 0;
    protected static float $queryTimeMs = 0.0;

    public function handle(Request $request, Closure $next): Response
    {
        $config = (array) config('profiling.requests');

        if (! ($config['enabled'] ?? false) || $request->is('up')) {
            return $next($request);
        }

        static::ensureListener();
        static::$queryCount = 0;
        static::$queryTimeMs = 0.0;

        $start = microtime(true);
        $memoryStart = memory_get_usage(true);

        $response = $next($request);

        $durationMs = round((microtime(true) - $start) * 1000, 2);
        $peakMb = round(memory_get_peak_usage(true) / 1048576, 2);
        $deltaMb = round((memory_get_usage(true) - $memoryStart) / 1048576, 2);

        $payload = [
            'method' => $request->method(),
            'path' => '/'.$request->path(),
            'route' => $request->route()?->getName(),
            'status' => $response->getStatusCode(),
            'duration_ms' => $durationMs,
            'memory_peak_mb' => $peakMb,
            'memory_delta_mb' => $deltaMb,
            'queries' => static::$queryCount,
            'queries_time_ms' => round(static::$queryTimeMs, 2),
        ];

        $heavy = $durationMs > (int) ($config['slow_ms'] ?? 1000)
            || $peakMb > (int) ($config['memory_mb'] ?? 128)
            || static::$queryCount > (int) ($config['max_queries'] ?? 100);

        // Log::info(..., context) — gunakan konteks array agar mudah dibaca.
        $logger = Log::channel('profiling');
        $heavy ? $logger->warning('PROFILE SLOW/HEAVY', $payload) : $logger->info('PROFILE', $payload);

        if ($config['expose_headers'] ?? false) {
            $response->headers->set('X-Debug-Duration-Ms', (string) $durationMs);
            $response->headers->set('X-Debug-Memory-Peak-Mb', (string) $peakMb);
            $response->headers->set('X-Debug-Queries', (string) static::$queryCount);
        }

        return $response;
    }

    /** Daftarkan listener query satu kali per proses (hitung jumlah & waktu). */
    protected static function ensureListener(): void
    {
        if (static::$listening) {
            return;
        }

        static::$listening = true;

        DB::listen(function ($query): void {
            static::$queryCount++;
            static::$queryTimeMs += $query->time;
        });
    }
}
