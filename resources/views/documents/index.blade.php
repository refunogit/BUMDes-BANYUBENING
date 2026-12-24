@extends('layouts.app')

@section('title', 'Dokumen Publik')
@section('meta_description', 'Dokumen resmi yang dipublikasikan: legalitas dan laporan.')

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Dokumen Publik</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Dokumen resmi BUMDes yang dipublikasikan untuk transparansi.</p>
        </div>
    </section>

    <div class="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
        @forelse ($documents as $document)
            <a href="{{ route('documents.download', $document) }}" class="card mt-4 flex items-center gap-4 p-5 transition-shadow hover:shadow-md">
                <span class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-red-50 text-red-600">
                    <i data-lucide="file-text" class="h-6 w-6" aria-hidden="true"></i>
                </span>
                <span class="flex-1">
                    <span class="block font-bold">{{ $document->title }}</span>
                    @if ($document->description)
                        <span class="mt-0.5 block text-sm text-ink-500 dark:text-slate-400">{{ $document->description }}</span>
                    @endif
                    <span class="mt-1 block text-xs text-ink-500 dark:text-slate-400">{{ $document->type }} · {{ indonesian_date($document->published_at) }}</span>
                </span>
                <span class="badge-neutral shrink-0">PDF</span>
            </a>
        @empty
            <div class="todo-placeholder">Belum ada dokumen publik — <strong>TODO: KONFIRMASI BUMDes</strong>. Unggah dokumen resmi via panel admin dan tandai "publik".</div>
        @endforelse

        <div class="mt-8">{{ $documents->links() }}</div>
    </div>
@endsection
