<?php

use App\Models\FinancialNote;
use App\Models\FinancialReport;
use App\Models\User;
use Illuminate\Support\Facades\Hash;

beforeEach(function () {
    $this->superadmin = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);
});

it('url lama /admin diarahkan ke /panel-admin-bumdes (tanpa blank page)', function () {
    $this->get('/admin')->assertRedirect('/panel-admin-bumdes');
    $this->get('/admin/posts')->assertRedirect('/panel-admin-bumdes');
});

it('halaman login berada di /panel-admin-bumdes/masuk', function () {
    $this->get(route('login'))->assertOk()->assertSee('panel-admin-bumdes', false);
});

it('superadmin menambah, mengubah, dan menghapus baris laporan keuangan', function () {
    $this->actingAs($this->superadmin)
        ->post(route('admin.finance.store'), [
            'period' => '2026-12',
            'report_type' => 'laba_rugi',
            'item_group' => 'pendapatan',
            'label' => 'Pendapatan Usaha',
            'amount' => 50000000,
            'is_total' => 0,
            'urutan' => 1,
        ])->assertRedirect();

    $row = FinancialReport::query()->where('period', '2026-12')->where('label', 'Pendapatan Usaha')->firstOrFail();

    $this->actingAs($this->superadmin)
        ->put(route('admin.finance.update', $row), [
            'period' => '2026-12',
            'report_type' => 'laba_rugi',
            'item_group' => 'pendapatan',
            'label' => 'Pendapatan Usaha',
            'amount' => 52000000,
            'is_total' => 0,
            'urutan' => 1,
        ])->assertRedirect();

    expect($row->refresh()->amount)->toBe(52000000);

    $this->actingAs($this->superadmin)
        ->delete(route('admin.finance.destroy', $row))
        ->assertRedirect();

    expect(FinancialReport::query()->whereKey($row)->exists())->toBeFalse();
});

it('superadmin mengelola catatan laporan keuangan', function () {
    $this->actingAs($this->superadmin)
        ->post(route('admin.finance-notes.store'), [
            'period' => '2026-12',
            'title' => 'Kebijakan Akuntansi',
            'description' => 'Laporan disusun dengan basis kas.',
        ])->assertRedirect();

    $note = FinancialNote::query()->where('period', '2026-12')->firstOrFail();

    $this->actingAs($this->superadmin)
        ->delete(route('admin.finance-notes.destroy', $note))
        ->assertRedirect();

    expect(FinancialNote::query()->whereKey($note)->exists())->toBeFalse();
});

it('halaman unduh laporan hanya untuk superadmin (akun nonaktif ditolak)', function () {
    FinancialReport::query()->create([
        'period' => '2026-12', 'report_type' => 'laba_rugi',
        'label' => 'Pendapatan Usaha', 'amount' => 50000000,
    ]);

    $this->actingAs($this->superadmin)
        ->get(route('admin.finance.download', ['period' => '2026-12']))
        ->assertOk()
        ->assertSee('LAPORAN KEUANGAN');

    $this->actingAs(User::factory()->inactive()->create())
        ->get(route('admin.finance.download', ['period' => '2026-12']))
        ->assertForbidden();
});

it('publik: sakelar OFF maka tombol unduh seakan tidak pernah ada dan route unduh 404', function () {
    FinancialReport::query()->create([
        'period' => '2026-12', 'report_type' => 'laba_rugi', 'item_group' => 'pendapatan',
        'label' => 'Pendapatan Usaha', 'amount' => 50000000, 'urutan' => 1,
    ]);

    // Bawaan setting: OFF.
    $this->get(route('statistics.index'))
        ->assertOk()
        ->assertSee('Laporan Keuangan')
        ->assertSee('Pendapatan Usaha')
        ->assertDontSee('Unduh Infografis (PDF)')
        ->assertDontSee(route('admin.finance.download'));

    $this->get(route('infographic.download', ['period' => '2026-12']))->assertNotFound();
});

it('publik: sakelar ON di Pengaturan membuat tombol unduh infografis muncul dan PDF dapat dibuka', function () {
    \App\Models\Setting::query()->create([
        'key' => 'infographic_download_enabled', 'value' => '1', 'type' => 'toggle', 'is_public' => false,
    ]);
    FinancialReport::query()->create([
        'period' => '2026-12', 'report_type' => 'laba_rugi', 'item_group' => 'pendapatan',
        'label' => 'Pendapatan Usaha', 'amount' => 50000000, 'urutan' => 1,
    ]);
    \App\Models\FinancialNote::query()->create([
        'period' => '2026-12', 'title' => 'Kebijakan Akuntansi', 'description' => 'Basis kas.',
    ]);

    $this->get(route('statistics.index'))
        ->assertOk()
        ->assertSee('Unduh Infografis (PDF)')
        ->assertSee(route('infographic.download', ['period' => '2026-12']), false);

    $this->get(route('infographic.download', ['period' => '2026-12']))
        ->assertOk()
        ->assertSee('INFOGRAFIS LAPORAN KEUANGAN')
        ->assertSee('Pendapatan Usaha')
        ->assertSee('Kebijakan Akuntansi');

    // Periode tak dikenal -> 404 walau sakelar ON.
    $this->get(route('infographic.download', ['period' => '2099-01']))->assertNotFound();
});

it('akun nonaktif tidak dapat mengakses modul listrik (RBAC)', function () {
    $this->actingAs(User::factory()->inactive()->create())
        ->get(route('admin.electricity-customers.index'))
        ->assertForbidden();
});
