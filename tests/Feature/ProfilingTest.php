<?php

use App\Support\Profiler;
use Database\Factories\UnitFactory;
use Illuminate\Support\Facades\Log;

it('middleware profiling aktif menambahkan header debug', function () {
    config()->set('profiling.requests.enabled', true);
    config()->set('profiling.requests.expose_headers', true);

    $this->get(route('home'))
        ->assertOk()
        ->assertHeader('X-Debug-Duration-Ms')
        ->assertHeader('X-Debug-Memory-Peak-Mb')
        ->assertHeader('X-Debug-Queries');
});

it('middleware profiling nonaktif secara default (tanpa header)', function () {
    expect(config('profiling.requests.enabled'))->toBeFalse();

    $response = $this->get(route('home'))->assertOk();

    expect($response->headers->has('X-Debug-Duration-Ms'))->toBeFalse();
});

it('perintah bumdes:profile berjalan sukses dan menampilkan ringkasan', function () {
    UnitFactory::new()->count(3)->create();

    $this->artisan('bumdes:profile', ['--iterations' => 3])
        ->expectsOutputToContain('Profil memori')
        ->assertExitCode(0);
});

it('profiler menghasilkan pengukuran memori & durasi', function () {
    $result = Profiler::measure('uji-label', fn () => array_sum(range(1, 1000)));

    expect($result['label'])->toBe('uji-label')
        ->and($result['duration_ms'])->toBeFloat()->toBeGreaterThan(0)
        ->and($result['memory_peak_mb'])->toBeFloat()->toBeGreaterThan(0)
        ->and($result['memory_start_mb'])->toBeFloat();
});

it('profiler menolak stop tanpa start', function () {
    Profiler::stop('tidak-pernah-start');
})->throws(RuntimeException::class);

it('profiler menulis hasil ke channel profiling', function () {
    Log::shouldReceive('channel')->with('profiling')->andReturnSelf();
    Log::shouldReceive('info')->once();

    Profiler::measure('uji-log', fn () => null);
});
