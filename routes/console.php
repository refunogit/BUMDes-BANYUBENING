<?php

use Illuminate\Support\Facades\Schedule;

/*
|--------------------------------------------------------------------------
| Console Routes
|--------------------------------------------------------------------------
| Tugas terjadwal & pembersihan. Semua command custom auto-register
| dari app/Console/Commands (Laravel 12 auto-discovery).
*/

// Bersihkan log audit & kunjungan yang lebih tua dari 2 tahun (opsional).
Schedule::command('model:prune --model=App\\Models\\AuditLog --days=730')->weekly();

// BSSN — Cadangan Rutin: backup database + folder unggahan setiap minggu.
// Pastikan cron server aktif: * * * * * php artisan schedule:run (README §Pemeliharaan).
Schedule::command('bumdes:backup')->weeklyOn(0, '01:00');

// Privasi warga — tagihan listrik bulan lama terhapus otomatis tiap awal bulan
// (data pelanggan tetap). Berjalan 00:05 WIB tanggal 1.
Schedule::command('bumdes:electricity:reset')->monthlyOn(1, '00:05');

// Hapus pesan kontak masuk spam (terbaca & lebih tua dari 6 bulan).
Schedule::call(function () {
    \App\Models\Message::where('read_at', '<=', now()->subMonths(6))->delete();
})->weeklyOn(1, '02:00');

// Higiene memori worker: antrean saat ini "sync" (tanpa worker), namun jika
// nanti diganti database/redis, restart worker harian mencegah akumulasi
// memori jangka panjang. Pasangkan flag worker --max-jobs/--max-time/--memory
// (lihat README bagian Profiling & Memory Leak).
Schedule::command('queue:restart')->dailyAt('03:00');
