<?php

use App\Enums\Role;
use App\Models\User;
use Illuminate\Support\Facades\Hash;

it('menampilkan halaman login', function () {
    $this->get(route('login'))->assertOk()->assertSee('Email atau Username');
});

it('halaman login tampil profesional dengan tombol lihat sandi & tanpa nama bawaan', function () {
    $this->get(route('login'))
        ->assertOk()
        ->assertSee('Masuk ke Panel Pengelola')
        ->assertSee('Email atau Username')
        ->assertSee('Lihat sandi')
        ->assertSee('Ingat saya di perangkat ini')
        ->assertSee('Tidak ada pendaftaran mandiri')
        ->assertDontSee('BANYU BENING');
});

it('route register tidak tersedia (404)', function () {
    $this->get('/register')->assertNotFound();
});

it('admin dapat login dengan email', function () {
    $user = User::factory()->admin()->create([
        'email' => 'admin@example.test',
        'password' => Hash::make('password-rahasia'),
    ]);

    $response = $this->post(route('login.attempt'), [
        'identity' => 'admin@example.test',
        'password' => 'password-rahasia',
    ]);

    $response->assertRedirect(route('admin.dashboard'));
    $this->assertAuthenticatedAs($user);
});

it('admin dapat login dengan username', function () {
    User::factory()->admin()->create([
        'username' => 'adminbumdes',
        'password' => Hash::make('password-rahasia'),
    ]);

    $this->post(route('login.attempt'), [
        'identity' => 'adminbumdes',
        'password' => 'password-rahasia',
    ]);

    $this->assertAuthenticated();
});

it('menolak password salah dengan pesan generik', function () {
    User::factory()->admin()->create([
        'email' => 'admin@example.test',
        'password' => Hash::make('password-rahasia'),
    ]);

    $response = $this->post(route('login.attempt'), [
        'identity' => 'admin@example.test',
        'password' => 'password-salah',
    ]);

    $response->assertSessionHasErrors('identity');
    $errors = session('errors')->getBag('default')->all();
    expect($errors[0])->not->toContain('admin@example.test');
    $this->assertGuest();
});

it('menonaktifkan akun yang tidak aktif', function () {
    User::factory()->inactive()->create([
        'email' => 'nonaktif@example.test',
        'password' => Hash::make('password-rahasia'),
    ]);

    $this->post(route('login.attempt'), [
        'identity' => 'nonaktif@example.test',
        'password' => 'password-rahasia',
    ]);

    $this->assertGuest();
});

it('membatasi percobaan login (rate limit)', function () {
    config()->set('security.login_max_attempts', 2);

    User::factory()->admin()->create([
        'email' => 'admin@example.test',
        'password' => Hash::make('password-rahasia'),
    ]);

    foreach (range(1, 2) as $attempt) {
        $this->post(route('login.attempt'), [
            'identity' => 'admin@example.test',
            'password' => 'password-salah',
        ]);
    }

    $response = $this->post(route('login.attempt'), [
        'identity' => 'admin@example.test',
        'password' => 'password-salah',
    ]);

    $response->assertSessionHasErrors('identity');
    expect(session('errors')->getBag('default')->first())->toContain('Terlalu banyak percobaan');
});

it('tamu tidak dapat mengakses dashboard admin', function () {
    $this->get(route('admin.dashboard'))->assertRedirect(route('login'));
});

it('satu peran superadmin terpasang dengan benar pada model', function () {
    $superadmin = User::factory()->admin()->create();

    expect($superadmin->isAdmin())->toBeTrue()
        ->and($superadmin->isSuperAdmin())->toBeTrue()
        ->and($superadmin->role)->toBe(Role::SuperAdmin)
        ->and($superadmin->role->label())->toBe('Super Admin')
        ->and($superadmin->canApproveStatistics())->toBeTrue();
});
