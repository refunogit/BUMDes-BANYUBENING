@extends('layouts.admin')

@section('title', $staff->exists ? 'Edit Pengurus' : 'Pengurus Baru')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">{{ $staff->exists ? 'Edit Pengurus' : 'Pengurus Baru' }}</h1>
        <a href="{{ route('admin.staff.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <form method="POST" action="{{ $staff->exists ? route('admin.staff.update', $staff) : route('admin.staff.store') }}" enctype="multipart/form-data" class="mt-6 max-w-3xl">
        @csrf
        @if ($staff->exists) @method('PUT') @endif

        <div class="card space-y-5 p-6">
            <div>
                <label for="name" class="label">Nama <span class="text-red-600">*</span></label>
                <input id="name" name="name" value="{{ old('name', $staff->name) }}" required minlength="3" maxlength="120" class="input" aria-required="true">
            </div>
            <div>
                <label for="position" class="label">Jabatan</label>
                <input id="position" name="position" value="{{ old('position', $staff->position) }}" maxlength="120" placeholder="Direktur / Sekretaris / Bendahara" class="input">
            </div>
            <div>
                <label for="bio" class="label">Biodata singkat</label>
                <textarea id="bio" name="bio" rows="3" maxlength="1000" class="textarea min-h-16">{{ old('bio', $staff->bio) }}</textarea>
            </div>
            <div>
                <label for="photo" class="label">Foto</label>
                @if ($staff->photo)
                    <img src="{{ FileUpload::url($staff->photo) }}" alt="Foto saat ini" class="mt-1 h-32 w-32 rounded-full object-cover">
                @endif
                <input id="photo" type="file" name="photo" accept=".jpg,.jpeg,.png,.webp" class="mt-2 w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
            </div>
            <div class="grid grid-cols-2 gap-4">
                <div>
                    <label for="sort_order" class="label">Urutan</label>
                    <input id="sort_order" name="sort_order" type="number" min="0" max="999" value="{{ old('sort_order', $staff->sort_order ?? 0) }}" class="input">
                </div>
                <label class="flex items-center gap-2 pt-7 text-sm font-semibold">
                    <input type="checkbox" name="is_active" value="1" @checked(old('is_active', $staff->is_active ?? true)) class="h-4 w-4 rounded border-clay-300 text-forest-700">
                    Aktif (tampil publik)
                </label>
            </div>
        </div>

        <div class="mt-6 flex gap-3">
            <button type="submit" class="btn-primary"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
            <a href="{{ route('admin.staff.index') }}" class="btn-ghost">Batal</a>
        </div>
    </form>
@endsection
