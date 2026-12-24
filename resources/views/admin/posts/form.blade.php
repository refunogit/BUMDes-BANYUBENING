@extends('layouts.admin')

@section('title', $post->exists ? 'Edit Berita' : 'Tulis Berita')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">{{ $post->exists ? 'Edit Berita' : 'Tulis Berita Baru' }}</h1>
        <a href="{{ route('admin.posts.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <form method="POST" action="{{ $post->exists ? route('admin.posts.update', $post) : route('admin.posts.store') }}" enctype="multipart/form-data" class="mt-6 grid gap-6 lg:grid-cols-3">
        @csrf
        @if ($post->exists) @method('PUT') @endif

        <div class="space-y-6 lg:col-span-2">
            <div class="card p-6">
                <div class="space-y-5">
                    <div>
                        <label for="title" class="label">Judul <span class="text-red-600">*</span></label>
                        <input id="title" name="title" value="{{ old('title', $post->title) }}" required minlength="5" maxlength="150" class="input" aria-required="true">
                    </div>
                    <div>
                        <label for="excerpt" class="label">Ringkasan <span class="font-normal text-ink-500">(opsional; otomatis diambil dari isi bila kosong)</span></label>
                        <textarea id="excerpt" name="excerpt" rows="2" maxlength="300" class="textarea min-h-16">{{ old('excerpt', $post->excerpt) }}</textarea>
                    </div>
                    <div>
                        <label for="body" class="label">Isi <span class="font-normal text-ink-500">(HTML sederhana diizinkan; otomatis disanitasi)</span></label>
                        <textarea id="body" name="body" rows="14" class="textarea font-mono text-xs">{{ old('body', $post->body) }}</textarea>
                        <p class="mt-2 text-xs text-ink-500">Tag diizinkan: p, h2, h3, ul/ol/li, strong, em, a (href), img, table. Tag script &amp; atribut on* dibuang otomatis.</p>
                    </div>
                </div>
            </div>
        </div>

        <div class="space-y-6">
            <div class="card p-6">
                <h2 class="font-bold">Publikasi</h2>
                <div class="mt-4 space-y-4">
                    <div>
                        <label for="status" class="label">Status <span class="text-red-600">*</span></label>
                        <select id="status" name="status" class="select" aria-required="true">
                            @foreach ($statuses as $status)
                                <option value="{{ $status->value }}" @selected(old('status', $post->status) === $status->value)>{{ $status->label() }}</option>
                            @endforeach
                        </select>
                        @unless (auth()->user()?->isAdmin())
                            <p class="mt-2 text-xs text-ink-500">Catatan: hanya Admin yang dapat mem-publish. Editor menyimpan sebagai draft.</p>
                        @endunless
                    </div>
                    <div>
                        <label for="category" class="label">Kategori <span class="text-red-600">*</span></label>
                        <select id="category" name="category" class="select" aria-required="true">
                            @foreach ($categories as $category)
                                <option value="{{ $category->value }}" @selected(old('category', $post->category) === $category->value)>{{ $category->label() }}</option>
                            @endforeach
                        </select>
                    </div>
                    <div>
                        <label for="published_at" class="label">Tanggal terbit</label>
                        <input id="published_at" name="published_at" type="datetime-local" value="{{ old('published_at', $post->published_at?->format('Y-m-d\TH:i')) }}" class="input">
                        <p class="mt-2 text-xs text-ink-500">Kosongkan: diisi otomatis waktu publikasi.</p>
                    </div>
                </div>
            </div>

            <div class="card p-6">
                <h2 class="font-bold">Gambar Utama</h2>
                @if ($post->featured_image)
                    <img src="{{ FileUpload::url($post->featured_image) }}" alt="Gambar saat ini" class="mt-3 h-40 w-full rounded-xl object-cover">
                    <label class="mt-3 flex items-center gap-2 text-sm">
                        <input type="checkbox" name="replace_image" value="1" class="h-4 w-4 rounded border-clay-300 text-forest-700">
                        Ganti gambar
                    </label>
                @endif
                <input type="file" name="featured_image" accept=".jpg,.jpeg,.png,.webp" class="mt-3 w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
                <p class="mt-2 text-xs text-ink-500">JPG/PNG/WebP maks 2 MB.</p>
            </div>

            <button type="submit" class="btn-primary w-full"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
        </div>
    </form>
@endsection
