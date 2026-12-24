<?php

use App\Models\ElectricityBill;
use App\Models\ElectricityCustomer;
use App\Models\User;
use Illuminate\Support\Facades\Hash;

beforeEach(function () {
    $this->superadmin = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);
});

it('halaman publik pembayaran listrik tampil', function () {
    $this->get(route('electricity.check'))->assertOk()->assertSee('Pembayaran Listrik Warga');
});

it('warga dapat melihat tagihan dengan nama + id pelanggan yang cocok', function () {
    $customer = ElectricityCustomer::query()->create([
        'customer_code' => 'PL-001',
        'name' => 'Suparmin',
        'tariff' => '1300 VA',
    ]);

    $customer->bills()->create([
        'period' => now()->format('Y-m'),
        'usage_kwh' => 120,
        'base_amount' => 150000,
        'admin_bank_fee' => 2500,
        'service_fee' => 1000,
        'fine_amount' => 10000,
    ]);

    // Set tanggal simulasi: tanggal 10 -> masa aktif (tanpa denda).
    Carbon\Carbon::setTestNow(Carbon\Carbon::create(now()->year, now()->month, 10, 12, 0, 0, 'Asia/Jakarta'));

    $this->post(route('electricity.submit'), [
        'name' => 'Suparmin',
        'customer_code' => 'pl-001', // ID case-insensitive
    ])->assertRedirect(route('electricity.check'));

    $this->get(route('electricity.check'))
        ->assertOk()
        ->assertSee('Suparmin')
        ->assertSee('Masa Aktif')
        ->assertSee('153.500'); // 150.000 + 2.500 + 1.000 (tanpa denda)

    Carbon\Carbon::setTestNow();
});

it('masa denda (tanggal 21+) menambahkan denda ke total dan menampilkan status merah', function () {
    $customer = ElectricityCustomer::query()->create(['customer_code' => 'PL-002', 'name' => 'Siti Aminah']);

    $customer->bills()->create([
        'period' => now()->format('Y-m'),
        'usage_kwh' => 80,
        'base_amount' => 100000,
        'admin_bank_fee' => 2500,
        'service_fee' => 0,
        'fine_amount' => 20000,
    ]);

    Carbon\Carbon::setTestNow(Carbon\Carbon::create(now()->year, now()->month, 25, 9, 0, 0, 'Asia/Jakarta'));

    $this->post(route('electricity.submit'), [
        'name' => 'Siti Aminah',
        'customer_code' => 'PL-002',
    ])->assertRedirect();

    $this->get(route('electricity.check'))
        ->assertOk()
        ->assertSee('Masa Denda')
        ->assertSee('122.500'); // 100.000 + 2.500 + 20.000 denda

    Carbon\Carbon::setTestNow();
});

it('batas tenggang (tanggal 16-20) tanpa denda', function () {
    $customer = ElectricityCustomer::query()->create(['customer_code' => 'PL-003', 'name' => 'Bambang Sutrisno']);

    $customer->bills()->create([
        'period' => now()->format('Y-m'),
        'usage_kwh' => 60,
        'base_amount' => 90000,
        'admin_bank_fee' => 2500,
        'service_fee' => 0,
        'fine_amount' => 5000,
    ]);

    Carbon\Carbon::setTestNow(Carbon\Carbon::create(now()->year, now()->month, 18, 8, 0, 0, 'Asia/Jakarta'));

    $this->post(route('electricity.submit'), [
        'name' => 'Bambang Sutrisno',
        'customer_code' => 'PL-003',
    ])->assertRedirect();

    $this->get(route('electricity.check'))
        ->assertOk()
        ->assertSee('Masa Tenggang')
        ->assertSee('92.500'); // tanpa denda

    Carbon\Carbon::setTestNow();
});

it('nama yang tidak cocok ditolak dengan pesan generik (anti penyalahgunaan identitas)', function () {
    $customer = ElectricityCustomer::query()->create(['customer_code' => 'PL-004', 'name' => 'Warga Asli']);

    $customer->bills()->create([
        'period' => now()->format('Y-m'),
        'usage_kwh' => 50,
        'base_amount' => 70000,
        'admin_bank_fee' => 2500,
        'service_fee' => 0,
        'fine_amount' => 0,
    ]);

    $this->post(route('electricity.submit'), [
        'name' => 'Orang Lain',
        'customer_code' => 'PL-004',
    ])->assertSessionHasErrors();

    $this->post(route('electricity.submit'), [
        'name' => 'Warga Asli',
        'customer_code' => 'PL-TIDAK-ADA',
    ])->assertSessionHasErrors();
});

it('honeypot ditolak dan input berbahaya dibersihkan/ditolak', function () {
    $this->post(route('electricity.submit'), [
        'name' => 'Bot Spam',
        'customer_code' => "PL-005' OR 1=1 --", // regex menolak karakter asing
        'website' => '',
    ])->assertSessionHasErrors('customer_code');

    $this->post(route('electricity.submit'), [
        'name' => '<script>alert(1)</script>Budi',
        'customer_code' => 'PL-005',
        'website' => 'spam.example',
    ])->assertSessionHasErrors('website');
});

it('superadmin mengelola pelanggan & tagihan; nonaktif tidak bisa (RBAC)', function () {
    $this->actingAs($this->superadmin)
        ->post(route('admin.electricity-customers.store'), [
            'customer_code' => 'PL-101',
            'name' => 'Pelanggan Baru',
            'tariff' => '900 VA',
            'is_active' => 1,
        ])->assertRedirect(route('admin.electricity-customers.index'));

    $customer = ElectricityCustomer::query()->where('customer_code', 'PL-101')->firstOrFail();

    $this->actingAs($this->superadmin)
        ->post(route('admin.electricity-bills.store'), [
            'electricity_customer_id' => $customer->id,
            'period' => now()->format('Y-m'),
            'usage_kwh' => 90,
            'base_amount' => 120000,
            'admin_bank_fee' => 2500,
            'service_fee' => 0,
            'fine_amount' => 0,
        ])->assertRedirect();

    // Input ulang periode sama -> updateOrCreate, tidak dobel.
    $this->actingAs($this->superadmin)
        ->post(route('admin.electricity-bills.store'), [
            'electricity_customer_id' => $customer->id,
            'period' => now()->format('Y-m'),
            'usage_kwh' => 95,
            'base_amount' => 125000,
            'admin_bank_fee' => 2500,
            'service_fee' => 0,
            'fine_amount' => 0,
        ])->assertRedirect();

    expect($customer->bills()->count())->toBe(1)
        ->and($customer->bills()->first()->base_amount)->toBe(125000);

    $this->actingAs(User::factory()->inactive()->create())
        ->get(route('admin.electricity-bills.index'))
        ->assertForbidden();
});

it('reset menghapus tagihan tetapi pelanggan tetap tersimpan (manual & command)', function () {
    $customer = ElectricityCustomer::query()->create(['customer_code' => 'PL-201', 'name' => 'Warga Reset']);
    $lastMonth = now()->subMonth()->format('Y-m');

    $customer->bills()->create([
        'period' => $lastMonth,
        'usage_kwh' => 40,
        'base_amount' => 60000,
        'admin_bank_fee' => 0,
        'service_fee' => 0,
        'fine_amount' => 0,
    ]);

    $this->actingAs($this->superadmin)
        ->post(route('admin.electricity-bills.reset'), ['period' => $lastMonth])
        ->assertRedirect();

    expect(ElectricityBill::query()->where('period', $lastMonth)->count())->toBe(0)
        ->and(ElectricityCustomer::query()->whereKey($customer)->exists())->toBeTrue();

    // Command juga bekerja (dipakai scheduler tanggal 1, 00:05 WIB).
    $customer->bills()->create(['period' => now()->subMonth()->format('Y-m'), 'usage_kwh' => 10, 'base_amount' => 20000]);
    $this->artisan('bumdes:electricity:reset')->assertSuccessful();

    expect(ElectricityBill::query()->where('period', '<', now()->format('Y-m'))->count())->toBe(0);
});
