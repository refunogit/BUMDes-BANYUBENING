@extends('layouts.admin')

@section('title', $unit->exists ? 'Edit Unit' : 'Unit Baru')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">{{ $unit->exists ? 'Edit Unit Usaha' : 'Unit Usaha Baru' }}</h1>
        <a href="{{ route('admin.units.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <form method="POST" action="{{ $unit->exists ? route('admin.units.update', $unit) : route('admin.units.store') }}" enctype="multipart/form-data" class="mt-6 max-w-3xl">
        @csrf
        @if ($unit->exists) @method('PUT') @endif

        <div class="card space-y-5 p-6">
            <div>
                <label for="unit_category_id" class="label">Kelompok Unit <span class="text-red-600">*</span></label>
                <select id="unit_category_id" name="unit_category_id" required class="select" aria-required="true">
                    <option value="">— Pilih kelompok —</option>
                    @foreach ($categories as $category)
                        <option value="{{ $category->id }}" @selected(old('unit_category_id', $unit->unit_category_id) == $category->id)>{{ $category->name }}</option>
                    @endforeach
                </select>
                <p class="mt-2 text-xs text-ink-500">Belum ada kelompok yang cocok? <a href="{{ route('admin.unit-categories.index') }}" class="font-semibold text-forest-700 underline">Kelola kelompok</a>.</p>
            </div>
            <div>
                <label for="name" class="label">Nama Unit <span class="text-red-600">*</span></label>
                <input id="name" name="name" value="{{ old('name', $unit->name) }}" required minlength="3" maxlength="120" class="input" aria-required="true">
            </div>
            <div>
                <label for="short_description" class="label">Deskripsi Singkat <span class="font-normal text-ink-500">(untuk kartu/katalog, maks 200 karakter)</span></label>
                <input id="short_description" name="short_description" value="{{ old('short_description', $unit->short_description) }}" maxlength="200" class="input">
            </div>
            <div>
                <label for="description" class="label">Deskripsi Lengkap</label>
                <textarea id="description" name="description" rows="6" maxlength="5000" class="textarea">{{ old('description', $unit->description) }}</textarea>
            </div>
            <div>
                <label for="image" class="label">Gambar Unit</label>
                @if ($unit->image)
                    <img src="{{ FileUpload::url($unit->image) }}" alt="Gambar saat ini" class="mt-1 h-40 w-full rounded-xl object-cover">
                @endif
                <input id="image" type="file" name="image" accept=".jpg,.jpeg,.png,.webp" class="mt-2 w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
                <p class="mt-2 text-xs text-ink-500">JPG/PNG/WebP maks 2 MB.</p>
            </div>
            <div class="grid grid-cols-2 gap-4">
                <div>
                    <label for="sort_order" class="label">Urutan</label>
                    <input id="sort_order" name="sort_order" type="number" min="0" max="999" value="{{ old('sort_order', $unit->sort_order ?? 0) }}" class="input">
                </div>
                <label class="flex items-center gap-2 pt-7 text-sm font-semibold">
                    <input type="checkbox" name="is_active" value="1" @checked(old('is_active', $unit->is_active ?? true)) class="h-4 w-4 rounded border-clay-300 text-forest-700">
                    Aktif (tampil publik)
                </label>
            </div>
        </div>

        <div class="mt-6 flex gap-3">
            <button type="submit" class="btn-primary"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
            <a href="{{ route('admin.units.index') }}" class="btn-ghost">Batal</a>
        </div>
    </form>
@endsection
