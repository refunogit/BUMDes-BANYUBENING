<?php

use App\Models\DigitalService;
use App\Models\User;
use Illuminate\Support\Facades\Hash;

beforeEach(function () {
    $this->superadmin = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);
});

it('beranda menampilkan seksi promosi layanan digital yang aktif', function () {
    DigitalService::query()->create([
        'category' => 'ewallet',
        'name' => 'Top Up E-Wallet',
        'operators' => 'DANA, GoPay, OVO, GrabPay, ShopeePay',
        'price_note' => 'Biaya admin menyesuaikan',
        'is_active' => true,
        'urutan' => 10,
    ]);
    DigitalService::query()->create([
        'category' => 'token_listrik',
        'name' => 'Token Listrik PLN Prabayar',
        'is_active' => true,
        'urutan' => 20,
    ]);

    $this->get(route('home'))
        ->assertOk()
        ->assertSee('Layanan Digital Harian')
        ->assertSee('Top Up E-Wallet')
        ->assertSee('DANA, GoPay, OVO, GrabPay, ShopeePay')
        ->assertSee('Token Listrik PLN Prabayar')
        ->assertSee('bukan pembayaran daring'); // penegasan informatif, bukan transaksi
});

it('halaman layanan juga menampilkan seksi layanan digital', function () {
    DigitalService::query()->create([
        'category' => 'pulsa_data',
        'name' => 'Pulsa All Operator',
        'is_active' => true,
        'urutan' => 10,
    ]);

    $this->get(route('services.index'))
        ->assertOk()
        ->assertSee('Pulsa All Operator');
});

it('layanan nonaktif disembunyikan dari publik', function () {
    DigitalService::query()->create([
        'category' => 'game',
        'name' => 'Top Up Game Rahasia',
        'is_active' => false,
        'urutan' => 10,
    ]);

    $this->get(route('home'))
        ->assertOk()
        ->assertDontSee('Top Up Game Rahasia');
});

it('superadmin dapat menambah, mengubah, dan menghapus layanan digital', function () {
    $this->actingAs($this->superadmin)
        ->post(route('admin.digital-services.store'), [
            'category' => 'bpjs',
            'name' => 'Pembayaran BPJS Kesehatan',
            'operators' => 'BPJS Kesehatan',
            'description' => 'Bayar iuran tanpa ke kantor cabang.',
            'price_note' => 'Biaya admin menyesuaikan',
            'is_active' => 1,
            'urutan' => 10,
        ])->assertRedirect(route('admin.digital-services.index'));

    $service = DigitalService::query()->where('name', 'Pembayaran BPJS Kesehatan')->firstOrFail();

    $this->actingAs($this->superadmin)
        ->put(route('admin.digital-services.update', $service), [
            'category' => 'bpjs',
            'name' => 'Pembayaran BPJS Kesehatan',
            'operators' => 'BPJS Kesehatan',
            'description' => 'Bayar iuran kelas I, II, dan III.',
            'price_note' => 'Biaya admin menyesuaikan',
            'is_active' => 1,
            'urutan' => 5,
        ])->assertRedirect();

    expect($service->refresh()->urutan)->toBe(5);

    $this->actingAs($this->superadmin)
        ->delete(route('admin.digital-services.destroy', $service))
        ->assertRedirect();

    expect(DigitalService::query()->whereKey($service)->exists())->toBeFalse();
});

it('kategori di luar daftar ditolak dan akun nonaktif tidak dapat mengelola (RBAC)', function () {
    $this->actingAs($this->superadmin)
        ->post(route('admin.digital-services.store'), [
            'category' => 'kategori-palugada',
            'name' => 'Layanan Aneh',
            'is_active' => 1,
            'urutan' => 0,
        ])->assertSessionHasErrors('category');

    $this->actingAs(User::factory()->inactive()->create())
        ->get(route('admin.digital-services.index'))
        ->assertForbidden();
});

it('seeder mengisi daftar awal lengkap tanpa angka biaya karangan', function () {
    $this->seed(\Database\Seeders\DigitalServiceSeeder::class);

    $names = DigitalService::query()->pluck('name')->all();

    expect($names)->toContain('Pulsa All Operator')
        ->toContain('Token Listrik PLN Prabayar')
        ->toContain('Top Up E-Wallet')
        ->toContain('Pembayaran BPJS Kesehatan')
        ->toContain('Top Up Game');

    // Tidak ada nominal rupiah dikarang di seeder.
    DigitalService::query()->get()->each(function ($service) {
        if ($service->price_note) {
            expect($service->price_note)->toContain('TODO: KONFIRMASI BUMDes');
        }
    });
});
