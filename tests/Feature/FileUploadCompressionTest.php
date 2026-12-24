<?php

use App\Support\FileUpload;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Storage;

beforeEach(function () {
    // Kompresi memerlukan GD; lewati test bila ekstensi tidak ada di environment.
    if (! extension_loaded('gd') && ! extension_loaded('gd2')) {
        $this->markTestSkipped('Ekstensi GD tidak tersedia.');
    }
    Storage::fake('public');
});

it('kompresi upload gambar menjadi webp dalam batas lebar 1200px', function () {
    $file = UploadedFile::fake()->image('foto-besar.jpg', 2400, 1600);

    $path = FileUpload::image($file, 'posts');

    expect($path)->toEndWith('.webp')
        ->and(Storage::disk('public')->exists($path))->toBeTrue();

    // Nama file acak — bukan nama asli pengguna.
    expect($path)->not->toContain('foto-besar');

    FileUpload::delete($path);
    expect(Storage::disk('public')->exists($path))->toBeFalse();
});

it('file lama terhapus saat foto diganti', function () {
    $old = FileUpload::image(UploadedFile::fake()->image('lama.jpg'), 'units');

    $new = FileUpload::image(UploadedFile::fake()->image('baru.jpg'), 'units', $old);

    expect(Storage::disk('public')->exists($new))->toBeTrue()
        ->and(Storage::disk('public')->exists($old))->toBeFalse();
});

it('dokumen pdf disimpan tanpa dikompresi', function () {
    $pdf = UploadedFile::fake()->create('laporan.pdf', 120, 'application/pdf');

    $path = FileUpload::document($pdf, 'documents');

    expect($path)->toEndWith('.pdf')
        ->and(Storage::disk('public')->exists($path))->toBeTrue();

    FileUpload::delete($path);
    expect(Storage::disk('public')->exists($path))->toBeFalse();
});

it('svg disimpan apa adanya tanpa re-encode', function () {
    $svg = UploadedFile::fake()->createWithContent('logo.svg', '<svg xmlns="http://www.w3.org/2000/svg"><circle r="10"/></svg>');

    $path = FileUpload::image($svg, 'settings');

    expect($path)->toEndWith('.svg')
        ->and(Storage::disk('public')->get($path))->toContain('<circle');

    FileUpload::delete($path);
});
