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
                        <x-admin.wysiwyg name="body" :value="$post->body" placeholder="Tulis isi berita di sini — tebal, miring, warna, ukuran huruf, daftar, dan tautan tersedia di toolbar." min-height="min-h-72"/>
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
                            <p class="mt-2 text-xs text-ink-500">Catatan: Super Admin dapat mem-publish; berita lain tersimpan sebagai draft.</p>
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
                <div class="mt-3">
                    @include('admin.components.image-uploader', ['name' => 'featured_image', 'label' => 'Gambar utama', 'current' => $post->featured_image])
                </div>
            </div>

            <button type="submit" class="btn-primary w-full"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
        </div>
    </form>
@endsection
