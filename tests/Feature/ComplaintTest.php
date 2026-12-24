<?php

use App\Models\Complaint;
use App\Models\User;
use Illuminate\Support\Facades\Hash;

function loginAdmin(): User
{
    $user = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);
    test()->actingAs($user);

    return $user;
}

it('pengaduan tersimpan dan menghasilkan kode tiket BMD-YYYY-NNN', function () {
    $response = $this->post(route('complaints.store'), [
        'nama_pelapor' => 'Siti Warga',
        'kontak_pelapor' => '081234567890',
        'kategori_aduan' => 'layanan_unit_usaha',
        'isi_aduan' => 'Pelayanan sewa alat di unit usaha kurang ramah, mohon bimbingan ke pengelola.',
    ]);

    $complaint = Complaint::query()->latest('id')->first();

    expect($complaint)->not->toBeNull()
        ->and($complaint->kode_tiket)->toMatch('/^BMD-\d{4}-\d{3,}$/')
        ->and($complaint->status->value)->toBe('menunggu')
        ->and($complaint->ip_address)->not->toBeNull();

    $response->assertRedirect(route('complaints.create'));
    $this->followRedirects($response)
        ->assertOk()
        ->assertSee($complaint->kode_tiket);
});

it('honeypot terisi ditolak', function () {
    $this->post(route('complaints.store'), [
        'nama_pelapor' => 'Bot Spam',
        'kontak_pelapor' => '08999999999',
        'kategori_aduan' => 'lainnya',
        'isi_aduan' => 'Spam otomatis yang harusnya ditolak sistem honeypot ini.',
        'website' => 'https://spam.example',
    ])->assertSessionHasErrors('website');

    expect(Complaint::query()->where('nama_pelapor', 'Bot Spam')->exists())->toBeFalse();
});

it('validasi isi terlalu pendek dan kategori tidak dikenal ditolak', function () {
    $this->post(route('complaints.store'), [
        'nama_pelapor' => 'Warga',
        'kontak_pelapor' => '08123',
        'kategori_aduan' => 'bukan_kategori',
        'isi_aduan' => 'terlalu pendek',
    ])->assertSessionHasErrors(['isi_aduan', 'kategori_aduan']);
});

it('pelacakan tiket menampilkan status dan balasan tanpa identitas pelapor', function () {
    $complaint = Complaint::query()->create([
        'kode_tiket' => 'BMD-2026-001',
        'nama_pelapor' => 'Rahasia Total',
        'kontak_pelapor' => 'rahasia@contoh.id',
        'kategori_aduan' => 'infrastruktur_desa',
        'isi_aduan' => 'Isi aduan rahasia pelapor yang tidak boleh bocor di halaman publik.',
        'status' => 'diproses',
        'balasan_admin' => 'Terima kasih, tim kami sedang meninjau laporan Anda.',
    ]);

    $this->get(route('complaints.track', ['kode' => 'BMD-2026-001']))
        ->assertOk()
        ->assertSee('BMD-2026-001')
        ->assertSee('Diproses')
        ->assertSee('Tim kami sedang meninjau')
        ->assertDontSee('Rahasia Total')
        ->assertDontSee('rahasia@contoh.id')
        ->assertDontSee('Isi aduan rahasia pelapor');

    $this->get(route('complaints.track', ['kode' => 'bmd-2026-001'])) // huruf kecil tetap ditemukan
        ->assertOk()
        ->assertSee('BMD-2026-001');

    $this->get(route('complaints.track', ['kode' => 'BMD-2026-404']))
        ->assertOk()
        ->assertSee('tidak ditemukan');
});

it('admin mengubah status dan balasan tampil di pelacakan publik', function () {
    loginAdmin();

    $complaint = Complaint::query()->create([
        'kode_tiket' => 'BMD-2026-002',
        'nama_pelapor' => 'Warga B',
        'kontak_pelapor' => '082222222222',
        'kategori_aduan' => 'saran_aspirasi',
        'isi_aduan' => 'Usulan pembelian alat pertanian baru untuk sewa kepada warga desa.',
    ]);

    $this->put(route('admin.complaints.update', $complaint), [
        'status' => 'selesai',
        'balasan_admin' => 'Usulan disetujui dan alat sudah tersedia.',
    ])->assertRedirect(route('admin.complaints.show', $complaint));

    expect($complaint->refresh()->status->value)->toBe('selesai');

    $this->get(route('complaints.track', ['kode' => 'BMD-2026-002']))
        ->assertOk()
        ->assertSee('Selesai')
        ->assertSee('alat sudah tersedia');
});

it('superadmin dapat membaca/membalas/menghapus pengaduan (peran tunggal)', function () {
    $superadmin = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);
    $complaint = Complaint::query()->create([
        'kode_tiket' => 'BMD-2026-003',
        'nama_pelapor' => 'Warga C',
        'kontak_pelapor' => '083333333333',
        'kategori_aduan' => 'lainnya',
        'isi_aduan' => 'Aduan lain-lain untuk pengujian RBAC panel admin.',
    ]);

    $this->actingAs($superadmin)->get(route('admin.complaints.index'))->assertOk();

    $this->actingAs($superadmin)
        ->put(route('admin.complaints.update', $complaint), ['status' => 'diproses'])
        ->assertRedirect(route('admin.complaints.show', $complaint));

    $this->actingAs($superadmin)
        ->delete(route('admin.complaints.destroy', $complaint))
        ->assertRedirect(route('admin.complaints.index'));

    expect(Complaint::query()->whereKey($complaint)->exists())->toBeFalse();
});

it('akun nonaktif tidak dapat mengakses modul pengaduan (RBAC)', function () {
    $blocked = User::factory()->inactive()->create();
    $this->actingAs($blocked)->get(route('admin.complaints.index'))->assertForbidden();
});

it('input pengaduan dibersihkan dari tag HTML (anti-XSS, BSSN)', function () {
    $this->post(route('complaints.store'), [
        'nama_pelapor' => '<script>alert("x")</script>Budi',
        'kontak_pelapor' => '0812<b>34</b>567890',
        'kategori_aduan' => 'lainnya',
        'isi_aduan' => '<img src=x onerror=alert(1)>Aduan tentang lampu jalan padam sejak minggu lalu di RT 02.',
    ])->assertRedirect();

    $complaint = Complaint::query()->latest('id')->first();
    expect($complaint->nama_pelapor)->toBe('Budi')
        ->and($complaint->kontak_pelapor)->toBe('081234567890')
        ->and($complaint->isi_aduan)->toStartWith('Aduan tentang lampu jalan')
        ->and($complaint->isi_aduan)->not->toContain('<img');
});

it('non-admin publik tidak dapat mengakses modul pengaduan admin', function () {
    $this->get(route('admin.complaints.index'))->assertRedirect(route('login'));
});

it('pengaduan dibatasi 3 per 10 menit per IP', function () {
    $payload = [
        'nama_pelapor' => 'Warga Rate',
        'kontak_pelapor' => '084444444444',
        'kategori_aduan' => 'lainnya',
        'isi_aduan' => 'Pengujian rate limit pengaduan tiga kali per sepuluh menit per IP.',
    ];

    for ($i = 0; $i < 3; $i++) {
        $this->post(route('complaints.store'), $payload)->assertRedirect();
    }

    $this->post(route('complaints.store'), $payload)->assertStatus(429);
});
