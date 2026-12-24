<?php

namespace App\Console\Commands;

use App\Enums\Role;
use App\Models\User;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Validator;

use function Laravel\Prompts\password;
use function Laravel\Prompts\text;

/**
 * Membuat / mereset akun superadmin dari CLI (aman, tanpa registrasi mandiri).
 * Hanya ada satu peran: superadmin (keputusan pemilik produk 24 Des 2026).
 * Akun dibuat dengan password_changed_at = NULL sehingga wajib mengganti
 * sandi bawaan saat login pertama (middleware password.changed).
 *
 * Pemakaian:
 *   php artisan bumdes:admin                        # interaktif
 *   php artisan bumdes:admin --email=a@b.c --name="Nama" --username=admin --password=... --force
 */
class CreateAdminCommand extends Command
{
    protected $signature = 'bumdes:admin
        {--name= : Nama lengkap admin}
        {--email= : Email admin}
        {--username= : Username (opsional, untuk login selain email)}
        {--password= : Password minimal 8 karakter (huruf besar + kecil + angka)}
        {--force : Perbarui akun bila email sudah ada}';

    protected $description = 'Membuat atau mereset akun admin/pengguna BUMDes (akun pertama via CLI)';

    public function handle(): int
    {
        $name = $this->option('name') ?? text('Nama lengkap', required: true, maxlength: 120);
        $email = $this->option('email') ?? text('Email', required: true, maxlength: 150);
        $username = $this->option('username') ?? text('Username (boleh dikosongkan)', maxlength: 40);
        $role = Role::SuperAdmin->value;

        $password = $this->option('password');
        if (! $password) {
            $password = password('Password (min. 8 karakter: huruf besar + kecil + angka; boleh paste)', required: true, validate: fn ($v) => preg_match('/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$/', (string) $v) ? null : 'Password minimal 8 karakter dengan huruf besar, huruf kecil, dan angka.');
        }

        $validator = Validator::make([
            'name' => $name, 'email' => $email, 'username' => $username,
            'role' => $role, 'password' => $password,
        ], [
            'name' => ['required', 'string', 'min:3', 'max:120'],
            'email' => ['required', 'email:rfc', 'max:150'],
            'username' => ['nullable', 'string', 'min:3', 'max:40', 'alpha_dash'],
            'role' => ['required', 'in:'.implode(',', array_column(Role::cases(), 'value'))],
            'password' => ['required', 'string', 'min:8', 'max:64', 'regex:/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).+$/'],
        ], [
            'password.regex' => 'Password harus minimal 8 karakter dengan huruf besar, huruf kecil, dan angka.',
        ]);

        if ($validator->fails()) {
            foreach ($validator->errors()->all() as $error) {
                $this->error($error);
            }

            return self::FAILURE;
        }

        $user = User::withTrashed()->where('email', $email)->first();

        if ($user) {
            if (! $this->option('force') && ! $this->confirm("Email {$email} sudah terdaftar. Reset nama/password/role akun ini?")) {
                return self::FAILURE;
            }

            $user->forceFill([
                'name' => $name,
                'username' => $username ?: $user->username,
                'password' => Hash::make($password),
                'role' => $role,
                'is_active' => true,
                'deleted_at' => null,
                'password_changed_at' => null,
            ])->save();

            $this->info("Akun {$email} diperbarui.");

            return self::SUCCESS;
        }

        $user = User::query()->create([
            'name' => $name,
            'email' => $email,
            'username' => $username ?: null,
            'password' => Hash::make($password),
            'role' => $role,
            'is_active' => true,
            'email_verified_at' => now(),
            'password_changed_at' => null,
        ]);

        $this->info("Akun berhasil dibuat: {$user->email} dengan role {$user->role->label()}.");
        $this->line('Login di: '.config('app.url').'/panel-admin-bumdes/masuk');
        $this->line('Saat login pertama, Anda akan diminta mengganti sandi bawaan.');

        return self::SUCCESS;
    }
}
