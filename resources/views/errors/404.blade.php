@extends('layouts.app')

@section('title', 'Halaman tidak ditemukan')

@section('content')
    <div class="mx-auto flex max-w-3xl flex-col items-center px-4 py-24 text-center sm:px-6">
        <i data-lucide="compass" class="h-16 w-16 text-clay-300" aria-hidden="true"></i>
        <h1 class="mt-6 text-5xl font-extrabold text-forest-800">404</h1>
        <p class="mt-3 text-lg text-ink-700 dark:text-slate-200">Halaman yang Anda cari tidak ditemukan atau sudah dipindahkan.</p>
        <a href="{{ route('home') }}" class="btn-primary mt-8"><i data-lucide="home" class="h-4 w-4"></i> Kembali ke Beranda</a>
    </div>
@endsection
