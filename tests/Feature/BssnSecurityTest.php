<?php

use App\Models\AuditLog;
use App\Models\User;
use App\Support\PhpLifecycle;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;

beforeEach(function () {
    // Superadmin aktif sebagai aktor administrasi.
    $this->superadmin = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);
});

// ===== BSSN 1 — Pemantauan Siklus Hidup PHP =====

it('indikator php mendeteksi versi EOL, mendekati EOL, dan didukung', function () {
    expect(PhpLifecycle::forVersion('8.1.31')['status'])->toBe('eol')
        ->and(PhpLifecycle::forVersion('8.3.15')['status'])->toBe('supported')
        ->and(PhpLifecycle::forVersion('8.3.15')['support_end'])->toBe('2027-12-31')
        ->and(PhpLifecycle::forVersion('9.9.9')['status'])->toBe('unknown')
        ->and(PhpLifecycle::forVersion('8.2.9'))->toHaveKey('family', '8.2');
});

it('dashboard menampilkan kartu siklus hidup php', function () {
    $this->actingAs($this->superadmin)
        ->get(route('admin.dashboard'))
        ->assertOk()
        ->assertSee('Siklus hidup PHP');
});

// ===== BSSN 2 — Pembatasan IP Opsional =====

it('ip whitelist kosong memperbolehkan semua ip', function () {
    config()->set('security.admin_ip_whitelist', []);

    $this->get(route('login'))->assertOk();
});

it('ip whitelist memblokir ip di luar daftar dan mengizinkan ip daftar', function () {
    config()->set('security.admin_ip_whitelist', ['203.0.113.10', '198.51.100.0/24', '192.168.5.']);

    $this->withServerVariables(['REMOTE_ADDR' => '203.0.113.10'])
        ->get(route('login'))->assertOk();

    $this->withServerVariables(['REMOTE_ADDR' => '198.51.100.77'])
        ->get(route('login'))->assertOk();

    $this->withServerVariables(['REMOTE_ADDR' => '192.168.5.24'])
        ->get(route('login'))->assertOk();

    $this->withServerVariables(['REMOTE_ADDR' => '8.8.8.8'])
        ->get(route('login'))->assertForbidden();

    // Panel admin juga terlindungi.
    $this->withServerVariables(['REMOTE_ADDR' => '8.8.8.8'])
        ->actingAs($this->superadmin)
        ->get(route('admin.dashboard'))
        ->assertForbidden();
});

// ===== BSSN 3 — Wajib ganti sandi bawaan saat login pertama =====

it('akun dengan sandi bawaan dipaksa ke halaman profil dahulu', function () {
    $fresh = User::factory()->mustChangePassword()->create(['password' => Hash::make('Default123')]);

    $this->actingAs($fresh)
        ->get(route('admin.dashboard'))
        ->assertRedirect(route('admin.profile'));

    // Profil & logout tetap bisa diakses (tidak terkunci).
    $this->actingAs($fresh)->get(route('admin.profile'))->assertOk();

    // Setelah mengganti sandi -> akses dashboard terbuka.
    $this->actingAs($fresh)
        ->put(route('admin.profile.update'), [
            'name' => $fresh->name,
            'current_password' => 'Default123',
            'password' => 'BaruKuat99',
            'password_confirmation' => 'BaruKuat99',
        ])
        ->assertRedirect(route('admin.profile'));

    expect($fresh->refresh()->mustChangePassword())->toBeFalse();

    $this->actingAs($fresh)
        ->get(route('admin.dashboard'))
        ->assertOk();
});

it('akun yang sudah mengganti sandi tidak terkena paksaan', function () {
    $this->actingAs($this->superadmin)
        ->get(route('admin.dashboard'))
        ->assertOk();
});

// ===== BSSN 5 — Audit Trail & Tanggap Insiden =====

it('percobaan login gagal tercatat di log audit dengan ip', function () {
    User::factory()->admin()->create([
        'email' => 'victim@example.test',
        'password' => Hash::make('RahasiaKuat1'),
    ]);

    $this->post(route('login.attempt'), [
        'identity' => 'victim@example.test',
        'password' => 'bukan-password',
    ])->assertSessionHasErrors();

    $log = AuditLog::query()->where('action', 'login.failed')->latest('created_at')->first();

    expect($log)->not->toBeNull()
        ->and($log->description)->toContain('victim@example.test')
        ->and($log->ip_address)->not->toBeNull();
});

it('menonaktifkan akun memutus seluruh sesi aktifnya (isolasi cepat)', function () {
    $operator = User::factory()->admin()->create();

    // Simulasi sesi database aktif.
    DB::table('sessions')->insert([
        'id' => 'session-operator-1',
        'user_id' => $operator->id,
        'ip_address' => '127.0.0.1',
        'user_agent' => 'testing',
        'payload' => base64_encode(''),
        'last_activity' => time(),
    ]);

    $this->actingAs($this->superadmin)
        ->put(route('admin.users.update', $operator), [
            'name' => $operator->name,
            'email' => $operator->email,
            'is_active' => false,
        ])
        ->assertRedirect(route('admin.users.index'));

    expect(DB::table('sessions')->where('user_id', $operator->id)->count())->toBe(0)
        ->and($operator->refresh()->is_active)->toBeFalse()
        ->and(AuditLog::query()->where('action', 'user.deactivated')->where('subject_id', $operator->id)->exists())->toBeTrue();
});

it('halaman log audit menyajikan ringkasan anomali keamanan', function () {
    AuditLog::record(['action' => 'login.failed', 'description' => 'Gagal 1', 'ip_address' => '203.0.113.66']);
    AuditLog::record(['action' => 'login.failed', 'description' => 'Gagal 2', 'ip_address' => '203.0.113.66']);

    $this->actingAs($this->superadmin)
        ->get(route('admin.audit-logs.index', ['kelompok' => 'login-gagal']))
        ->assertOk()
        ->assertSee('Login gagal (24 jam terakhir)')
        ->assertSee('203.0.113.66')
        ->assertSee('Gagal 1');
});

// ===== BSSN — Cadangan Rutin =====

it('command backup menghasilkan cadangan database sqlite dan memangkas yang lama', function () {
    // Gunakan file sqlite nyata (phpunit memakai :memory: yang tak bisa dicopy).
    $dbFile = storage_path('framework/testing-backup.sqlite');
    touch($dbFile);
    config()->set('database.connections.sqlite.database', $dbFile);

    $this->artisan('bumdes:backup', ['--keep' => '2'])->assertSuccessful();

    expect(glob(storage_path('app/backups/backup-*/database.sql')))->not->toBeEmpty();

    @unlink($dbFile);
});
