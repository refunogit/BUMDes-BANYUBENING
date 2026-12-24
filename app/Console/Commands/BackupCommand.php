<?php

namespace App\Console\Commands;

use Illuminate\Console\Command;
use Illuminate\Support\Facades\Process;

/**
 * BSSN — Cadangan Rutin (Automated Backup):
 * mencadangkan database + folder unggahan (storage/app/public) ke
 * storage/app/backups/backup-<timestamp>/. Jadwal mingguan terdaftar di
 * routes/console.php; di shared hosting aktifkan cron hosting panel
 * (lihat README bagian keamanan).
 *
 * Pemakaian:
 *   php artisan bumdes:backup            # langsung
 *   php artisan bumdes:backup --keep=8   # simpan 8 cadangan terbaru
 */
class BackupCommand extends Command
{
    protected $signature = 'bumdes:backup {--keep=4 : Jumlah cadangan yang dipertahankan} {--quiet : Tanpa output detail}';

    protected $description = 'Mencadangkan database + folder unggahan ke storage/app/backups (BSSN: cadangan rutin)';

    public function handle(): int
    {
        $keep = max(1, (int) $this->option('keep'));
        $stamp = now()->format('Ymd-His');
        $dir = storage_path('app/backups/backup-'.$stamp);

        if (! is_dir($dir) && ! mkdir($dir, 0755, true) && ! is_dir($dir)) {
            $this->error('Tidak dapat membuat folder cadangan: '.$dir);

            return self::FAILURE;
        }

        $dbOk = $this->backupDatabase($dir);
        $filesOk = $this->backupUploads($dir);

        $this->pruneOldBackups(storage_path('app/backups'), $keep);

        if ($this->option('quiet')) {
            $this->line('backup '.$stamp.' db='.($dbOk ? 'ok' : 'skip').' files='.($filesOk ? 'ok' : 'skip'));
        } else {
            $this->info('Cadangan tersimpan di: '.$dir);
            $this->info('Database: '.($dbOk ? 'berhasil' : 'dilewati (lihat log di atas)'));
            $this->info('Folder unggahan: '.($filesOk ? 'berhasil' : 'dilewati (lihat log di atas)'));
            $this->line('Cadangan lama dipangkas, menyimpan '.$keep.' terbaru.');
        }

        return ($dbOk || $filesOk) ? self::SUCCESS : self::FAILURE;
    }

    protected function backupDatabase(string $dir): bool
    {
        $connection = (string) config('database.default');
        $target = $dir.'/database.sql';

        if ($connection === 'sqlite') {
            $source = (string) config('database.connections.sqlite.database');

            if (! is_file($source)) {
                $this->warn('File SQLite tidak ditemukan: '.$source);

                return false;
            }

            copy($source, $target);

            return true;
        }

        if ($connection === 'mysql') {
            $binary = (string) env('BACKUP_MYSQLDUMP_PATH', 'mysqldump');

            $cmd = sprintf(
                '%s --host=%s --port=%s --user=%s --single-transaction --quick %s > %s',
                escapeshellarg($binary),
                escapeshellarg((string) config('database.connections.mysql.host')),
                escapeshellarg((string) config('database.connections.mysql.port')),
                escapeshellarg((string) config('database.connections.mysql.username')),
                escapeshellarg((string) config('database.connections.mysql.database')),
                escapeshellarg($target),
            );

            // Password via env var mysqldump agar tidak muncul di process list.
            $result = Process::env(['MYSQL_PWD' => (string) config('database.connections.mysql.password')])
                ->timeout(600)
                ->run($cmd);

            if (! $result->successful() || ! is_file($target) || filesize($target) === 0) {
                $this->warn('mysqldump gagal: '.$result->errorOutput() ?: 'output kosong');
                $this->line('Tip: cek mysqldump ada di PATH atau set BACKUP_MYSQLDUMP_PATH.');
                $this->line('Alternatif: aktifkan backup otomatis MySQL dari panel hosting.');

                return false;
            }

            return true;
        }

        $this->warn('Driver database "'.$connection.'" belum didukung command ini.');

        return false;
    }

    protected function backupUploads(string $dir): bool
    {
        $source = storage_path('app/public');
        $target = $dir.'/uploads.zip';

        if (! is_dir($source)) {
            $this->warn('Folder unggahan tidak ada: '.$source);

            return false;
        }

        // Prioritas ZipArchive (tersedia di hampir semua hosting PHP), lalu tar.
        if (class_exists(\ZipArchive::class)) {
            $zip = new \ZipArchive;

            if ($zip->open($target, \ZipArchive::CREATE | \ZipArchive::OVERWRITE) === true) {
                $files = new \RecursiveIteratorIterator(
                    new \RecursiveDirectoryIterator($source, \FilesystemIterator::SKIP_DOTS),
                );

                foreach ($files as $file) {
                    $zip->addFile((string) $file, ltrim(str_replace($source, '', (string) $file), '/\\'));
                }

                $zip->close();

                return true;
            }

            $this->warn('ZipArchive gagal membuka target.');

            return false;
        }

        $result = Process::timeout(600)->run(sprintf('tar -czf %s -C %s .', escapeshellarg($dir.'/uploads.tar.gz'), escapeshellarg($source)));

        if ($result->successful() && is_file($dir.'/uploads.tar.gz')) {
            return true;
        }

        $this->warn('Arsip unggahan gagal (ZipArchive & tar tidak tersedia).');

        return false;
    }

    protected function pruneOldBackups(string $base, int $keep): void
    {
        $dirs = glob($base.'/backup-*') ?: [];

        usort($dirs, fn ($a, $b) => strcmp($b, $a));

        foreach (array_slice($dirs, $keep) as $old) {
            $this->recurseDelete($old);
        }
    }

    protected function recurseDelete(string $dir): void
    {
        if (! is_dir($dir)) {
            return;
        }

        $items = new \RecursiveIteratorIterator(
            new \RecursiveDirectoryIterator($dir, \FilesystemIterator::SKIP_DOTS),
            \RecursiveIteratorIterator::CHILD_FIRST,
        );

        foreach ($items as $item) {
            $item->isDir() ? rmdir((string) $item) : unlink((string) $item);
        }

        rmdir($dir);
    }
}
