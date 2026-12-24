<?php

use App\Enums\StatisticStatus;
use App\Models\BusinessStatistic;
use App\Models\StatisticApproval;
use App\Models\User;
use Database\Factories\BusinessStatisticFactory;
use Database\Factories\UnitFactory;
use Illuminate\Support\Facades\Hash;

function loginAs(string $role): User
{
    $user = User::factory()->create(['role' => $role, 'password' => Hash::make('password-rahasia')]);
    test()->actingAs($user);

    return $user;
}

it('editor dapat membuat statistik tapi tidak dapat menyetujui', function () {
    $editor = loginAs('editor');
    $unit = UnitFactory::new()->create();

    $this->actingAs($editor)
        ->post(route('admin.statistics.store'), [
            'unit_id' => $unit->id,
            'period_type' => 'monthly',
            'period' => '2026-03',
            'omzet' => 1000000,
            'revenue' => 500000,
            'profit' => 250000,
        ])
        ->assertRedirect();

    $statistic = BusinessStatistic::query()->firstOrFail();
    expect($statistic->status)->toBe(StatisticStatus::Draft)
        ->and($statistic->version)->toBe(1)
        ->and($editor->can('approve', $statistic))->toBeFalse();
});

it('editor tidak dapat mengajukan persetujuan lalu menyetujui sendiri', function () {
    $editor = loginAs('editor');
    $unit = UnitFactory::new()->create();
    $statistic = BusinessStatisticFactory::new()->for($unit)->create(['status' => StatisticStatus::Draft->value]);

    // Submit diizinkan untuk editor.
    expect($editor->can('submit', $statistic))->toBeTrue();

    $statistic->update(['status' => StatisticStatus::Submitted->value]);

    // Approve ditolak untuk editor.
    expect($editor->can('approve', $statistic))->toBeFalse();

    $this->actingAs($editor)
        ->post(route('admin.statistics.approve', $statistic), ['reason' => 'OK'])
        ->assertForbidden();
});

it('admin dapat menyetujui statistik yang diajukan', function () {
    $admin = loginAs('admin');
    $unit = UnitFactory::new()->create();
    $statistic = BusinessStatisticFactory::new()->for($unit)->submitted()->create();

    expect($admin->can('approve', $statistic))->toBeTrue();

    $this->actingAs($admin)
        ->post(route('admin.statistics.approve', $statistic), ['reason' => 'Data sesuai laporan'])
        ->assertRedirect(route('admin.statistics.index'));

    $statistic->refresh();
    expect($statistic->status)->toBe(StatisticStatus::Approved)
        ->and($statistic->approved_by)->toBe($admin->id)
        ->and(StatisticApproval::query()->where('business_statistic_id', $statistic->id)->where('action', 'approved')->exists())->toBeTrue();
});

it('penolakan wajib mencantumkan alasan', function () {
    $admin = loginAs('admin');
    $unit = UnitFactory::new()->create();
    $statistic = BusinessStatisticFactory::new()->for($unit)->submitted()->create();

    $this->actingAs($admin)
        ->post(route('admin.statistics.reject', $statistic), ['reason' => ''])
        ->assertSessionHasErrors('reason');

    $this->actingAs($admin)
        ->post(route('admin.statistics.reject', $statistic), ['reason' => 'Angka tidak sesuai bukti'])
        ->assertRedirect(route('admin.statistics.index'));

    $statistic->refresh();
    expect($statistic->status)->toBe(StatisticStatus::Rejected)
        ->and($statistic->rejection_reason)->toBe('Angka tidak sesuai bukti');
});

it('mengubah statistik approved membuat versi baru sebagai draft', function () {
    $admin = loginAs('admin');
    $unit = UnitFactory::new()->create();
    $statistic = BusinessStatisticFactory::new()->for($unit)->approved()->create([
        'period' => '2026-02',
        'omzet' => 5000000,
        'version' => 1,
    ]);

    $this->actingAs($admin)
        ->put(route('admin.statistics.update', $statistic), [
            'unit_id' => $unit->id,
            'period_type' => 'monthly',
            'period' => '2026-02',
            'omzet' => 6000000,
            'revenue' => 3000000,
            'profit' => 1500000,
        ])
        ->assertRedirect();

    expect(BusinessStatistic::query()->count())->toBe(2);

    $newVersion = BusinessStatistic::query()->latest('id')->first();
    expect($newVersion->status)->toBe(StatisticStatus::Draft)
        ->and($newVersion->version)->toBe(2)
        ->and((float) $newVersion->omzet)->toBe(6000000.0);

    // Versi lama tetap approved (masih tampil publik).
    $statistic->refresh();
    expect($statistic->status)->toBe(StatisticStatus::Approved)
        ->and((float) $statistic->omzet)->toBe(5000000.0);
});

it('menyetujui versi baru menonaktifkan versi approved lama', function () {
    $admin = loginAs('admin');
    $unit = UnitFactory::new()->create();
    $old = BusinessStatisticFactory::new()->for($unit)->approved()->create(['period' => '2026-02', 'version' => 1]);
    $new = BusinessStatisticFactory::new()->for($unit)->create(['period' => '2026-02', 'version' => 2, 'status' => StatisticStatus::Submitted->value]);

    $this->actingAs($admin)
        ->post(route('admin.statistics.approve', $new), ['reason' => 'Revisi disetujui'])
        ->assertRedirect();

    expect($new->refresh()->status)->toBe(StatisticStatus::Approved);

    // Versi lama di-soft-delete sehingga hanya satu versi tampil publik.
    $oldFresh = BusinessStatistic::withTrashed()->find($old->id);
    expect($oldFresh->trashed())->toBeTrue();
});

it('direktur dapat menyetujui tetapi tidak mengelola pengguna', function () {
    $director = loginAs('director');
    $unit = UnitFactory::new()->create();
    $statistic = BusinessStatisticFactory::new()->for($unit)->submitted()->create();

    expect($director->can('approve', $statistic))->toBeTrue()
        ->and($director->can('create', \App\Models\User::class))->toBeFalse();

    $this->actingAs($director)->get(route('admin.users.index'))->assertForbidden();
});

it('editor tidak dapat mengakses pengaturan situs', function () {
    loginAs('editor');

    $this->get(route('admin.settings.index'))->assertForbidden();
});

it('admin dapat mengakses log audit', function () {
    loginAs('admin');

    $this->get(route('admin.audit-logs.index'))->assertOk();
});

it('login tercatat di log audit', function () {
    $user = User::factory()->admin()->create([
        'email' => 'audit@example.test',
        'password' => Hash::make('password-rahasia'),
    ]);

    $this->post(route('login.attempt'), [
        'identity' => 'audit@example.test',
        'password' => 'password-rahasia',
    ]);

    $this->assertDatabaseHas('audit_logs', ['action' => 'login', 'user_id' => $user->id]);
});
