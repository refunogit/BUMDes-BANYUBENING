<?php

namespace Database\Seeders;

use App\Enums\Role;
use App\Models\Setting;
use App\Models\User;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\Hash;

class DatabaseSeeder extends Seeder
{
    /**
     * Seeder utama:
     * - Akun admin awal (email/password diatur lewat env, TIDAK hardcode default lemah).
     * - Data placeholder situs yang jelas bertanda TODO: KONFIRMASI BUMDes.
     *
     * Data unit usaha / produk / statistik riil TIDAK dikarang di sini —
     * masukkan lewat panel admin setelah data resmi tersedia.
     */
    public function run(): void
    {
        $this->call(SettingsSeeder::class);

        $adminEmail = env('SEED_ADMIN_EMAIL', 'admin@bumdesbanyubening.local');
        $adminPassword = env('SEED_ADMIN_PASSWORD');

        $admin = User::query()->updateOrCreate(
            ['email' => $adminEmail],
            [
                'name' => 'Administrator BUMDes',
                'username' => 'admin',
                'role' => Role::Admin->value,
                'is_active' => true,
                'email_verified_at' => now(),
            ],
        );

        if ($adminPassword) {
            $admin->forceFill(['password' => Hash::make($adminPassword)])->save();
        } elseif (! $admin->password) {
            $this->command?->warn('SEED_ADMIN_PASSWORD tidak di-set; password admin belum diatur.');
            $this->command?->line('Gunakan: php artisan bumdes:admin --email='.$adminEmail.' --force');
        }

        // Akun contoh untuk pengujian role (hanya cocok untuk dev, password lemah).
        if (app()->environment(['local', 'testing', 'development'])) {
            User::query()->updateOrCreate(
                ['email' => 'editor@bumdesbanyubening.local'],
                ['name' => 'Editor Contoh (DEV)', 'username' => 'editor', 'role' => Role::Editor->value, 'is_active' => true, 'email_verified_at' => now(), 'password' => Hash::make('password-123')],
            );
            User::query()->updateOrCreate(
                ['email' => 'direktur@bumdesbanyubening.local'],
                ['name' => 'Direktur Contoh (DEV)', 'username' => 'direktur', 'role' => Role::Director->value, 'is_active' => true, 'email_verified_at' => now(), 'password' => Hash::make('password-123')],
            );

            $this->call(DemoContentSeeder::class);
        }

        $this->command?->info('Seeder selesai. Akun admin: '.$adminEmail);
    }
}
