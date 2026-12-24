<?php

namespace App\Console\Commands;

use App\Models\AuditLog;
use App\Models\ElectricityBill;
use Illuminate\Console\Command;

/**
 * BSSN/Privasi warga — reset otomatis tagihan listrik tiap awal bulan:
 * SEMUA tagihan bulan sebelumnya terhapus; data pelanggan (nama + ID) tetap
 * tersimpan agar admin cukup mengisi nominal bulan berjalan.
 * Pemakaian: php artisan bumdes:electricity:reset [--period=2026-01]
 */
class ElectricityResetCommand extends Command
{
    protected $signature = 'bumdes:electricity:reset {--period= : Periode tertentu (YYYY-MM); default: semua periode sebelum bulan berjalan}';

    protected $description = 'Menghapus tagihan listrik bulan lama (data pelanggan tetap) — jadwal otomatis tiap awal bulan';

    public function handle(): int
    {
        $period = $this->option('period');

        if (is_string($period) && preg_match('/^\d{4}-\d{2}$/', $period)) {
            $count = ElectricityBill::query()->where('period', $period)->delete();
        } else {
            $count = ElectricityBill::query()->where('period', '<', now()->format('Y-m'))->delete();
        }

        AuditLog::record([
            'user_id' => null,
            'action' => 'electricity-bill.reset',
            'subject_type' => 'electricity_bill',
            'subject_id' => null,
            'description' => "Reset otomatis tagihan listrik ({$count} baris dihapus; data pelanggan tetap).",
        ]);

        $this->info("Reset selesai: {$count} tagihan dihapus. Data pelanggan tetap tersimpan.");

        return self::SUCCESS;
    }
}
