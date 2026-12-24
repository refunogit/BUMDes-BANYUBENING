<?php

use App\Enums\DigitalServiceCategory;
use App\Models\DigitalService;
use App\Models\User;
use Illuminate\Support\Facades\Hash;

beforeEach(function () {
    $this->superadmin = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);
});

it('beranda menampilkan katalog loket sesuai desain (pencarian, filter, langkah transaksi)', function () {
    DigitalService::query()->create([
        'category' => 'ewallet',
        'name' => 'E-Wallet (DANA, OVO, GoPay)',
        'operators' => 'DANA, OVO, GoPay, ShopeePay, GrabPay',
        'description' => 'Isi saldo dompet digital favorit Anda.',
        'is_popular' => true,
        'is_available' => true,
        'is_active' => true,
        'urutan' => 10,
    ]);
    DigitalService::query()->create([
        'category' => 'token_listrik',
        'name' => 'Listrik PLN & Token',
        'description' => 'Beli token & bayar tagihan listrik PLN.',
        'is_popular' => true,
        'is_available' => true,
        'is_active' => true,
        'urutan' => 20,
    ]);

    $this->get(route('home'))
        ->assertOk()
        ->assertSee('Katalog Lengkap Loket')
        ->assertSee('Daftar Layanan Pembayaran di Loket BUMDes')
        ->assertSee('Cari layanan, misal PLN, DANA, BPJS')
        ->assertSee('E-Wallet (DANA, OVO, GoPay)')
        ->assertSee('DANA, OVO, GoPay, ShopeePay, GrabPay')
        ->assertSee('Listrik PLN & Token')
        ->assertSee('Populer')
        ->assertSee('Tersedia di Loket')
        ->assertSee('Tanya via WhatsApp')
        ->assertSee('Semua Layanan')
        ->assertSee('E-Wallet &amp; Pulsa', false)
        ->assertSee('Cara Mudah Bertransaksi di Loket BUMDes')
        ->assertSee('Terima Struk Bukti Resmi')
        ->assertSee('bukan pembayaran daring'); // penegasan informatif, bukan transaksi
});

it('halaman layanan juga menampilkan katalog loket', function () {
    DigitalService::query()->create([
        'category' => 'pulsa_data',
        'name' => 'Pulsa & Paket Data',
        'is_available' => true,
        'is_active' => true,
        'urutan' => 10,
    ]);

    $this->get(route('services.index'))
        ->assertOk()
        ->assertSee('Pulsa & Paket Data');
});

it('layanan nonaktif disembunyikan dari publik', function () {
    DigitalService::query()->create([
        'category' => 'game',
        'name' => 'Top Up Game Rahasia',
        'is_active' => false,
        'is_available' => true,
        'urutan' => 10,
    ]);

    $this->get(route('home'))
        ->assertOk()
        ->assertDontSee('Top Up Game Rahasia');
});

it('layanan yang belum tersedia di loket (mis. transfer & tarik tunai) disembunyikan dari publik', function () {
    DigitalService::query()->create([
        'category' => 'lainnya',
        'name' => 'Transfer & Tarik Tunai',
        'description' => 'Transfer antar bank & penarikan tunai.',
        'is_active' => true,
        'is_available' => false, // belum ada usahanya — siapkan dulu di panel
        'urutan' => 10,
    ]);

    $this->get(route('home'))
        ->assertOk()
        ->assertDontSee('Transfer & Tarik Tunai');

    // Tetap terlihat di panel agar admin bisa menampilkannya begitu aktif.
    $this->actingAs($this->superadmin)
        ->get(route('admin.digital-services.index'))
        ->assertOk()
        ->assertSee('Transfer & Tarik Tunai')
        ->assertSee('Belum Tersedia');
});

it('superadmin dapat menambah, mengubah, dan menghapus layanan digital beserta status populer/ketersediaan', function () {
    $this->actingAs($this->superadmin)
        ->post(route('admin.digital-services.store'), [
            'category' => 'bpjs',
            'name' => 'BPJS Kesehatan',
            'operators' => 'Nomor peserta BPJS',
            'description' => 'Bayar iuran BPJS Kesehatan bulanan.',
            'price_note' => 'Biaya admin menyesuaikan',
            'is_active' => 1,
            'is_available' => 1,
            'is_popular' => 1,
            'urutan' => 10,
        ])->assertRedirect(route('admin.digital-services.index'));

    $service = DigitalService::query()->where('name', 'BPJS Kesehatan')->firstOrFail();
    expect($service->is_popular)->toBeTrue()->and($service->is_available)->toBeTrue();

    // Layanan baru yang belum berjalan: tersimpan sebagai "belum tersedia".
    $this->actingAs($this->superadmin)
        ->post(route('admin.digital-services.store'), [
            'category' => 'lainnya',
            'name' => 'Transfer & Tarik Tunai',
            'description' => 'Transfer antar bank & penarikan tunai.',
            'is_active' => 1,
            'is_available' => 0,
            'is_popular' => 0,
            'urutan' => 90,
        ])->assertRedirect(route('admin.digital-services.index'));

    $transfer = DigitalService::query()->where('name', 'Transfer & Tarik Tunai')->firstOrFail();
    expect($transfer->is_available)->toBeFalse();

    $this->actingAs($this->superadmin)
        ->put(route('admin.digital-services.update', $service), [
            'category' => 'bpjs',
            'name' => 'BPJS Kesehatan',
            'operators' => 'Nomor peserta BPJS',
            'description' => 'Bayar iuran kelas I, II, dan III.',
            'price_note' => 'Biaya admin menyesuaikan',
            'is_active' => 1,
            'is_available' => 1,
            'is_popular' => 0,
            'urutan' => 5,
        ])->assertRedirect();

    expect($service->refresh()->urutan)->toBe(5)->and($service->is_popular)->toBeFalse();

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
            'is_available' => 1,
            'is_popular' => 0,
            'urutan' => 0,
        ])->assertSessionHasErrors('category');

    $this->actingAs(User::factory()->inactive()->create())
        ->get(route('admin.digital-services.index'))
        ->assertForbidden();
});

it('kategori baru dipetakan ke kelompok filter yang benar', function () {
    expect(DigitalServiceCategory::from('token_listrik')->filterGroup())->toBe('listrik_air')
        ->and(DigitalServiceCategory::from('pdam_air')->filterGroup())->toBe('listrik_air')
        ->and(DigitalServiceCategory::from('pulsa_data')->filterGroup())->toBe('ewallet_pulsa')
        ->and(DigitalServiceCategory::from('ewallet')->filterGroup())->toBe('ewallet_pulsa')
        ->and(DigitalServiceCategory::from('game')->filterGroup())->toBe('ewallet_pulsa')
        ->and(DigitalServiceCategory::from('internet_tv')->filterGroup())->toBe('internet_tv')
        ->and(DigitalServiceCategory::from('bpjs')->filterGroup())->toBe('bpjs_pajak')
        ->and(DigitalServiceCategory::from('pajak_pbb')->filterGroup())->toBe('bpjs_pajak')
        ->and(DigitalServiceCategory::filterChips())->toHaveKey('listrik_air', 'Listrik & Air')
        ->and(DigitalServiceCategory::filterChips())->toHaveKey('bpjs_pajak', 'BPJS & Pajak');
});

it('publik kosong sebelum superadmin mengisi data: katalog menampilkan empty state', function () {
    // Prinsip PRD: publik tidak menampilkan data contoh — semua data via panel admin.
    expect(DigitalService::query()->count())->toBe(0);

    $this->get(route('home'))
        ->assertOk()
        ->assertSee('Daftar Layanan Pembayaran di Loket BUMDes')
        ->assertSee('Daftar layanan loket akan segera diperbarui pengelola')
        ->assertDontSee('Tersedia di Loket');
});

it('deskripsi layanan disanitasi (script & event handler dibuang) saat disimpan superadmin', function () {
    $this->actingAs($this->superadmin)
        ->post(route('admin.digital-services.store'), [
            'category' => 'lainnya',
            'name' => 'Layanan Uji Sanitasi',
            'description' => '<p onclick="alert(1)">Deskripsi aman<script>alert(2)</script></p><span style="color:#ff0000;position:fixed">Merah</span>',
            'is_active' => 1,
            'is_available' => 1,
            'is_popular' => 0,
            'urutan' => 10,
        ])->assertRedirect();

    $service = DigitalService::query()->where('name', 'Layanan Uji Sanitasi')->firstOrFail();

    expect($service->description)->not->toContain('script')
        ->not->toContain('onclick')
        ->not->toContain('position')
        ->toContain('Deskripsi aman')
        ->toContain('color');
});
