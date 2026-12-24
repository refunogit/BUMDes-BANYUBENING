<?php

return [

    /*
    |--------------------------------------------------------------------------
    | Profiling & Deteksi Memory Leak
    |--------------------------------------------------------------------------
    | Infrastruktur profiling ringan TANPA dependensi tambahan:
    | - Middleware App\Http\Middleware\ProfileRequest  : profil per-request
    | - Command `php artisan bumdes:profile`           : profil operasi kunci
    | - Log channel `profiling`                        : storage/logs/profiling-*.log
    |
    | Aktifkan hanya saat diagnosa; jangan biarkan aktif permanen di produksi.
    */

    'requests' => [
        // Middleware profiling aktif? (default mati — aktifkan via env saat diagnosa)
        'enabled' => env('PROFILE_REQUESTS', false),

        // Sertakan header debug (X-Debug-Duration-Ms, X-Debug-Memory-Peak-Mb, X-Debug-Queries).
        'expose_headers' => env('PROFILE_HEADERS', false),

        // Ambang batas peringatan (masuk log level WARNING bila dilampaui).
        'slow_ms' => (int) env('PROFILE_SLOW_MS', 1000),
        'memory_mb' => (int) env('PROFILE_MEMORY_MB', 128),
        'max_queries' => (int) env('PROFILE_MAX_QUERIES', 100),
    ],

    'command' => [
        // Iterasi default `bumdes:profile`. Leak terlihat bila memori akhir terus
        // tumbuh antar-iterasi (setelah gc_collect_cycles). Disarankan >= 3.
        'iterations' => 3,

        // Pertumbuhan memori (MB) antar iterasi yang dianggap mencurigakan.
        'leak_threshold_mb' => 4,
    ],
];
