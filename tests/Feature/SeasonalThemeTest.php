<?php

use App\Models\Setting;
use App\Services\SeasonalThemeService;
use Illuminate\Support\Carbon;

/**
 * QC kalender otomatis (time-travel testing) — Carbon::setTestNow():
 * - 1 Januari / 31 Des → Tahun Baru
 * - 17 Agustus → Hari Kemerdekaan
 * - 10 Oktober → Default
 * - 1 Syawal (Idul Fitri) → tema eid (butuh ekstensi intl)
 * - Sakelar OFF → terkunci Default walau hari besar
 */
beforeEach(function () {
    // Pengaturan bawaan: sakelar ON.
    Setting::query()->create(['key' => 'seasonal_enabled', 'value' => '1', 'type' => 'toggle', 'is_public' => false]);
    $this->service = app(SeasonalThemeService::class);
});

it('tanggal biasa tetap tema default', function () {
    Carbon::setTestNow(Carbon::create(2026, 10, 10, 9, 0, 0, 'Asia/Jakarta'));

    $status = $this->service->current();

    expect($status['theme'])->toBeNull()
        ->and($status['label'])->toBe('Tampilan Normal (Default)');

    Carbon::setTestNow();
});

it('1 januari dan 31 desember memakai tema tahun baru', function () {
    Carbon::setTestNow(Carbon::create(2027, 1, 1, 8, 0, 0, 'Asia/Jakarta'));
    expect($this->service->current()['theme'])->toBe('new_year');

    Carbon::setTestNow(Carbon::create(2026, 12, 31, 20, 0, 0, 'Asia/Jakarta'));
    expect($this->service->current()['theme'])->toBe('new_year');

    // 3 Januari kembali default.
    Carbon::setTestNow(Carbon::create(2027, 1, 3, 0, 30, 0, 'Asia/Jakarta'));
    expect($this->service->current()['theme'])->toBeNull();

    Carbon::setTestNow();
});

it('rentang 15-19 agustus memakai tema kemerdekaan lalu kembali default', function () {
    Carbon::setTestNow(Carbon::create(2026, 8, 17, 10, 0, 0, 'Asia/Jakarta'));

    $status = $this->service->current();

    expect($status['theme'])->toBe('independence')
        ->and($status['ends_at']?->format('Y-m-d'))->toBe('2026-08-19');

    // 20 Agustus default.
    Carbon::setTestNow(Carbon::create(2026, 8, 20, 0, 30, 0, 'Asia/Jakarta'));
    expect($this->service->current()['theme'])->toBeNull();

    Carbon::setTestNow();
});

it('idul fitri terdeteksi otomatis via kalender hijriah (butuh ekstensi intl)', function () {
    if (! class_exists(IntlDateFormatter::class)) {
        $this->markTestSkipped('Ekstensi php-intl tidak tersedia di lingkungan ini.');
    }

    // Umm al-Qura: 1 Syawal 1447H jatuh 20 Maret 2026 (Idul Fitri 1447H).
    Carbon::setTestNow(Carbon::create(2026, 3, 20, 9, 0, 0, 'Asia/Jakarta'));

    $eidStart = $this->service->eidStart(2026);

    expect($eidStart)->not->toBeNull()
        ->and($this->service->current()['theme'])->toBe('eid');

    // H-1 juga aktif.
    Carbon::setTestNow(Carbon::create(2026, 3, 19, 9, 0, 0, 'Asia/Jakarta'));
    expect($this->service->current()['theme'])->toBe('eid');

    // H+4 kembali default.
    Carbon::setTestNow(Carbon::create(2026, 3, 24, 0, 30, 0, 'Asia/Jakarta'));
    expect($this->service->current()['theme'])->toBeNull();

    Carbon::setTestNow();
});

it('sakelar utama OFF mengunci tema default meski sedang hari besar', function () {
    Setting::query()->where('key', 'seasonal_enabled')->update(['value' => '0']);

    Carbon::setTestNow(Carbon::create(2026, 8, 17, 10, 0, 0, 'Asia/Jakarta'));

    $status = $this->service->current();

    expect($status['theme'])->toBeNull()
        ->and($status['blocked'])->toBeTrue()
        ->and($status['detected'])->toBe('Tema Hari Kemerdekaan RI');

    Carbon::setTestNow();
});

it('ucapan memakai teks kustom admin bila diisi', function () {
    Setting::query()->updateOrCreate(['key' => 'greeting_independence'], ['value' => 'Dirgahayu Desaku!', 'type' => 'textarea', 'is_public' => true]);

    Carbon::setTestNow(Carbon::create(2026, 8, 17, 10, 0, 0, 'Asia/Jakarta'));

    expect($this->service->current()['greeting'])->toBe('Dirgahayu Desaku!');

    Carbon::setTestNow();
});
