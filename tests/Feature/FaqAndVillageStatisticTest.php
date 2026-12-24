<?php

use App\Models\Faq;
use App\Models\User;
use App\Models\VillageStatistic;
use Illuminate\Support\Facades\Hash;

function loginAdmin2(): User
{
    $user = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);
    test()->actingAs($user);

    return $user;
}

it('admin menambah, mengubah, dan menghapus FAQ', function () {
    loginAdmin2();

    $this->post(route('admin.faqs.store'), [
        'pertanyaan' => 'Bagaimana cara menyewa alat desa?',
        'jawaban' => 'Datangi sekretariat BUMDes dengan membawa KTP dan isi formulir sewa.',
        'urutan' => 1,
    ])->assertRedirect(route('admin.faqs.index'));

    $faq = Faq::query()->where('pertanyaan', 'Bagaimana cara menyewa alat desa?')->first();
    expect($faq)->not->toBeNull();

    $this->put(route('admin.faqs.update', $faq), [
        'pertanyaan' => 'Bagaimana cara menyewa alat desa?',
        'jawaban' => 'Datangi sekretariat BUMDes pada jam layanan dengan membawa KTP.',
        'urutan' => 2,
    ])->assertRedirect(route('admin.faqs.index'));

    expect($faq->refresh()->urutan)->toBe(2);

    $this->delete(route('admin.faqs.destroy', $faq))->assertRedirect(route('admin.faqs.index'));
    expect(Faq::query()->whereKey($faq)->exists())->toBeFalse();
});

it('faq tampil sebagai accordion di halaman layanan publik', function () {
    Faq::query()->create([
        'pertanyaan' => 'Apakah PAMSIMAS dikelola BUMDes?',
        'jawaban' => 'Ya, tarif air dikelola melalui unit PAMSIMAS BUMDes.',
        'urutan' => 1,
    ]);

    $this->get(route('services.index'))
        ->assertOk()
        ->assertSee('Apakah PAMSIMAS dikelola BUMDes?')
        ->assertSee('tarif air dikelola');
});

it('admin kelola angka transparansi dan tampil sebagai counter beranda', function () {
    loginAdmin2();

    $this->post(route('admin.village-statistics.store'), [
        'label' => 'Mitra UMKM Binaan',
        'nilai' => 42,
        'urutan' => 3,
    ])->assertRedirect(route('admin.village-statistics.index'));

    $statistic = VillageStatistic::query()->where('label', 'Mitra UMKM Binaan')->first();
    expect($statistic)->not->toBeNull()->and($statistic->nilai)->toBe(42);

    $this->put(route('admin.village-statistics.update', $statistic), [
        'label' => 'Mitra UMKM Binaan',
        'nilai' => 50,
        'urutan' => 3,
    ])->assertRedirect(route('admin.village-statistics.index'));

    expect($statistic->refresh()->nilai)->toBe(50);

    $this->get(route('home'))
        ->assertOk()
        ->assertSee('Mitra UMKM Binaan')
        ->assertSee('50');

    $this->delete(route('admin.village-statistics.destroy', $statistic))->assertRedirect(route('admin.village-statistics.index'));
    expect(VillageStatistic::query()->whereKey($statistic)->exists())->toBeFalse();
});

it('superadmin mengelola FAQ dan angka transparansi (peran tunggal)', function () {
    $superadmin = User::factory()->admin()->create(['password' => Hash::make('password-rahasia')]);

    $this->actingAs($superadmin)->get(route('admin.faqs.index'))->assertOk();
    $this->actingAs($superadmin)->get(route('admin.village-statistics.index'))->assertOk();

    $this->actingAs($superadmin)
        ->post(route('admin.faqs.store'), [
            'pertanyaan' => 'FAQ dari superadmin?',
            'jawaban' => 'Superadmin mengelola seluruh modul dashboard.',
        ])
        ->assertRedirect(route('admin.faqs.index'));

    expect(Faq::query()->where('pertanyaan', 'FAQ dari superadmin?')->exists())->toBeTrue();
});

it('akun nonaktif tidak dapat mengelola FAQ (RBAC)', function () {
    $this->actingAs(User::factory()->inactive()->create())
        ->get(route('admin.faqs.index'))
        ->assertForbidden();
});

it('pengunjung umum tidak dapat mengakses modul admin FAQ', function () {
    $this->get(route('admin.faqs.index'))->assertRedirect(route('login'));
    $this->get(route('admin.village-statistics.index'))->assertRedirect(route('login'));
});
