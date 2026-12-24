@extends('layouts.app')

@section('title', 'Lacak Pengaduan')

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Lacak Pengaduan</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Masukkan kode tiket untuk melihat status terkini dan balasan resmi pengurus BUMDes.</p>
        </div>
    </section>

    <div class="mx-auto max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
        <div class="card p-6 sm:p-8">
            <form method="GET" action="{{ route('complaints.track') }}" class="flex flex-col gap-3 sm:flex-row">
                <input type="text" name="kode" value="{{ $code }}" placeholder="BMD-2026-084" required
                       class="input uppercase focus:border-forest-600 focus:ring-2 focus:ring-forest-500/30" aria-label="Kode tiket">
                <button type="submit" class="btn-primary shrink-0">
                    <i data-lucide="search" class="h-4 w-4"></i> Lacak
                </button>
            </form>
            <p class="mt-3 text-xs text-ink-500 dark:text-slate-400">
                Belum punya tiket? <a href="{{ route('complaints.create') }}" class="font-semibold text-forest-700 underline underline-offset-2">Kirim pengaduan</a> terlebih dahulu.
            </p>
        </div>

        @if ($code !== '' && $complaint === null)
            <div class="card mt-6 border border-amber-300 bg-amber-50 p-6 text-center" role="alert">
                <i data-lucide="search-x" class="mx-auto h-8 w-8 text-amber-600" aria-hidden="true"></i>
                <p class="mt-3 font-semibold text-amber-900">Kode tiket <span class="font-mono">{{ $code }}</span> tidak ditemukan.</p>
                <p class="mt-1 text-sm text-amber-800">Periksa kembali penulisan kode tiket Anda.</p>
            </div>
        @elseif ($complaint)
            <div class="card mt-6 overflow-hidden">
                <div class="border-b border-clay-200 dark:border-slate-700 bg-clay-50 dark:bg-slate-950 px-6 py-4">
                    <div class="flex flex-wrap items-center justify-between gap-3">
                        <p class="font-heading text-lg font-extrabold tracking-wide">{{ $complaint->kode_tiket }}</p>
                        <span class="badge {{ ['menunggu' => 'badge-warning', 'diproses' => 'badge-info', 'selesai' => 'badge-success'][$complaint->status->value] }}">{{ $complaint->status->label() }}</span>
                    </div>
                    <p class="mt-1 text-sm text-ink-500 dark:text-slate-400">
                        Kategori: {{ $complaint->kategori_aduan->label() }} · Diterima {{ indonesian_date($complaint->created_at) }}
                    </p>
                </div>

                {{-- Timeline status --}}
                <div class="px-6 py-5">
                    @php($reachedIndex = match ($complaint->status->value) { 'menunggu' => 0, 'diproses' => 1, default => 2 })
                    <ol class="flex items-center gap-2" aria-label="Status pengaduan">
                        @foreach (['menunggu' => 'Menunggu', 'diproses' => 'Diproses', 'selesai' => 'Selesai'] as $statusKey => $statusLabel)
                            @php($reached = $loop->index <= $reachedIndex)
                            <li class="flex flex-1 flex-col items-center gap-1.5 text-center">
                                <span class="flex h-8 w-8 items-center justify-center rounded-full {{ $reached ? 'bg-forest-600 text-white' : 'bg-clay-200 text-ink-500 dark:text-slate-400' }}" aria-hidden="true">
                                    <i data-lucide="{{ $reached ? 'check' : 'circle' }}" class="h-4 w-4"></i>
                                </span>
                                <span class="text-xs font-semibold {{ $reached ? 'text-forest-800' : 'text-ink-500 dark:text-slate-400' }}">{{ $statusLabel }}</span>
                            </li>
                        @endforeach
                    </ol>

                    {{-- Balasan resmi pengurus --}}
                    @if ($complaint->balasan_admin)
                        <div class="mt-6 rounded-xl border border-forest-200 bg-forest-50 p-4">
                            <p class="flex items-center gap-2 text-sm font-bold text-forest-800">
                                <i data-lucide="message-square" class="h-4 w-4"></i> Balasan resmi pengurus
                            </p>
                            <p class="mt-2 whitespace-pre-line text-sm leading-relaxed text-ink-700 dark:text-slate-200">{{ $complaint->balasan_admin }}</p>
                        </div>
                    @elseif ($complaint->status->value !== 'selesai')
                        <p class="mt-6 rounded-xl border border-clay-200 dark:border-slate-700 bg-clay-50 dark:bg-slate-950 p-4 text-sm text-ink-500 dark:text-slate-400">
                            Pengaduan Anda sedang ditangani oleh pengurus BUMDes. Balasan resmi akan tampil di halaman ini.
                        </p>
                    @endif
                </div>
            </div>
        @endif
    </div>
@endsection
