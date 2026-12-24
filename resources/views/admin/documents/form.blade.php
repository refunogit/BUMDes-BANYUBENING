@extends('layouts.admin')

@section('title', $document->exists ? 'Edit Dokumen' : 'Unggah Dokumen')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">{{ $document->exists ? 'Edit Dokumen' : 'Unggah Dokumen Baru' }}</h1>
        <a href="{{ route('admin.documents.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <form method="POST" action="{{ $document->exists ? route('admin.documents.update', $document) : route('admin.documents.store') }}" enctype="multipart/form-data" class="mt-6 max-w-3xl">
        @csrf
        @if ($document->exists) @method('PUT') @endif

        <div class="card space-y-5 p-6">
            <div>
                <label for="title" class="label">Judul <span class="text-red-600">*</span></label>
                <input id="title" name="title" value="{{ old('title', $document->title) }}" required minlength="3" maxlength="150" class="input" aria-required="true">
            </div>
            <div>
                <label for="description" class="label">Deskripsi</label>
                <textarea id="description" name="description" rows="3" maxlength="1000" class="textarea min-h-16">{{ old('description', $document->description) }}</textarea>
            </div>
            <div>
                <label for="file" class="label">Berkas PDF @unless ($document->exists) <span class="text-red-600">*</span> @endunless</label>
                @if ($document->file)
                    <p class="mt-1 text-sm font-semibold text-forest-700"><i data-lucide="file-text" class="inline h-4 w-4"></i> Berkas saat ini sudah ada. Centang untuk mengganti.</p>
                    <label class="mt-2 flex items-center gap-2 text-sm">
                        <input type="checkbox" name="replace_file" value="1" class="h-4 w-4 rounded border-clay-300 text-forest-700">
                        Ganti berkas
                    </label>
                    <input type="file" name="file" accept=".pdf" class="mt-2 w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800" @unless (old('replace_file')) disabled @endunless>
                @else
                    <input id="file" type="file" name="file" accept=".pdf" required class="mt-1 w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
                @endif
                <p class="mt-2 text-xs text-ink-500">Hanya PDF, maks 2 MB.</p>
            </div>
            <div class="grid gap-4 sm:grid-cols-2">
                <div>
                    <label for="type" class="label">Jenis</label>
                    <input id="type" name="type" value="{{ old('type', $document->type) }}" maxlength="50" placeholder="legalitas / laporan / kebijakan" class="input">
                </div>
                <div>
                    <label for="published_at" class="label">Tanggal dokumen</label>
                    <input id="published_at" name="published_at" type="date" value="{{ old('published_at', $document->published_at?->format('Y-m-d')) }}" class="input">
                </div>
            </div>
            <label class="flex items-center gap-2 text-sm font-semibold">
                <input type="checkbox" name="is_public" value="1" @checked(old('is_public', $document->is_public ?? false)) class="h-4 w-4 rounded border-clay-300 text-forest-700">
                Tandai sebagai dokumen publik (tampil di website)
            </label>
        </div>

        <div class="mt-6 flex gap-3">
            <button type="submit" class="btn-primary"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
            <a href="{{ route('admin.documents.index') }}" class="btn-ghost">Batal</a>
        </div>
    </form>

    @push('scripts')
        <script>
            // Aktifkan input file saat checkbox "ganti berkas" dicentang.
            document.querySelector('input[name="replace_file"]')?.addEventListener('change', function () {
                const fileInput = document.querySelector('input[name="file"]');
                if (fileInput) fileInput.disabled = !this.checked;
            });
        </script>
    @endpush
@endsection
