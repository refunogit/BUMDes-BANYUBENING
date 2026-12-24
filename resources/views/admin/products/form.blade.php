@extends('layouts.admin')

@section('title', $product->exists ? 'Edit Produk' : 'Produk Baru')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">{{ $product->exists ? 'Edit Produk' : 'Produk Baru' }}</h1>
        <a href="{{ route('admin.products.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <form method="POST" action="{{ $product->exists ? route('admin.products.update', $product) : route('admin.products.store') }}" enctype="multipart/form-data" class="mt-6 max-w-3xl">
        @csrf
        @if ($product->exists) @method('PUT') @endif

        <div class="card space-y-5 p-6">
            <div>
                <label for="unit_id" class="label">Unit Usaha <span class="text-red-600">*</span></label>
                <select id="unit_id" name="unit_id" required class="select" aria-required="true">
                    <option value="">— Pilih unit —</option>
                    @foreach ($units as $unit)
                        <option value="{{ $unit->id }}" @selected(old('unit_id', $product->unit_id ?: $preselectedUnit) == $unit->id)>{{ $unit->name }}</option>
                    @endforeach
                </select>
            </div>
            <div>
                <label for="name" class="label">Nama Produk <span class="text-red-600">*</span></label>
                <input id="name" name="name" value="{{ old('name', $product->name) }}" required minlength="2" maxlength="150" class="input" aria-required="true">
            </div>
            <div class="grid gap-4 sm:grid-cols-3">
                <div>
                    <label for="price" class="label">Harga (Rp) <span class="text-red-600">*</span></label>
                    <input id="price" name="price" type="number" min="0" step="100" value="{{ old('price', $product->price) }}" required class="input" aria-required="true">
                    <p class="mt-2 text-xs text-ink-500">Harga ditampilkan publik sesuai PRD.</p>
                </div>
                <div>
                    <label for="price_note" class="label">Satuan harga</label>
                    <input id="price_note" name="price_note" value="{{ old('price_note', $product->price_note) }}" maxlength="60" placeholder="per kg / per pcs" class="input">
                </div>
                <div>
                    <label for="unit_measure" class="label">Ukuran/satuan</label>
                    <input id="unit_measure" name="unit_measure" value="{{ old('unit_measure', $product->unit_measure) }}" maxlength="25" placeholder="kg, pcs, liter" class="input">
                </div>
            </div>
            <div>
                <label for="description" class="label">Deskripsi</label>
                <textarea id="description" name="description" rows="5" maxlength="5000" class="textarea">{{ old('description', $product->description) }}</textarea>
            </div>
            <div>
                <label for="image" class="label">Foto Produk</label>
                @if ($product->image)
                    <img src="{{ FileUpload::url($product->image) }}" alt="Foto saat ini" class="mt-1 h-40 w-full rounded-xl object-cover">
                @endif
                <input id="image" type="file" name="image" accept=".jpg,.jpeg,.png,.webp" class="mt-2 w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
                <p class="mt-2 text-xs text-ink-500">JPG/PNG/WebP maks 2 MB.</p>
            </div>
            <div class="grid grid-cols-2 gap-4">
                <div>
                    <label for="status" class="label">Status <span class="text-red-600">*</span></label>
                    <select id="status" name="status" class="select" aria-required="true">
                        @foreach (\App\Enums\ProductStatus::cases() as $status)
                            <option value="{{ $status->value }}" @selected(old('status', $product->status) === $status->value)>{{ $status->label() }}</option>
                        @endforeach
                    </select>
                </div>
                <div>
                    <label for="sort_order" class="label">Urutan</label>
                    <input id="sort_order" name="sort_order" type="number" min="0" max="999" value="{{ old('sort_order', $product->sort_order ?? 0) }}" class="input">
                </div>
            </div>
        </div>

        <div class="mt-6 flex gap-3">
            <button type="submit" class="btn-primary"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
            <a href="{{ route('admin.products.index') }}" class="btn-ghost">Batal</a>
        </div>
    </form>
@endsection
