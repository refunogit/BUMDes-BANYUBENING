@extends('layouts.admin')

@section('title', 'Pelanggan Listrik')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Pelanggan Listrik Desa</h1>
            <p class="mt-1 text-sm text-ink-500">Nama + ID pelanggan disimpan <strong>sekali</strong> dan dipakai ulang tiap bulan — admin tidak perlu mengetik ulang.</p>
        </div>
        <a href="{{ route('admin.electricity-bills.index') }}" class="btn-outline"><i data-lucide="receipt" class="h-4 w-4"></i> Kelola Tagihan</a>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <input name="q" value="{{ request('q') }}" type="search" placeholder="Cari nama / ID pelanggan..." class="input sm:max-w-xs">
        <button type="submit" class="btn-outline shrink-0">Cari</button>
    </form>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        <div class="lg:col-span-2">
            <div class="card overflow-x-auto">
                <table class="w-full text-sm">
                    <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                        <tr>
                            <th class="px-4 py-3">Nama</th>
                            <th class="px-4 py-3">ID Pelanggan</th>
                            <th class="px-4 py-3">Tarif/Daya</th>
                            <th class="px-4 py-3">Status</th>
                            <th class="px-4 py-3 text-right">Aksi</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-clay-200">
                        @forelse ($customers as $customer)
                            <tr class="hover:bg-clay-50">
                                <td class="px-4 py-3 font-semibold">{{ $customer->name }}</td>
                                <td class="px-4 py-3 font-mono text-xs">{{ $customer->customer_code }}</td>
                                <td class="px-4 py-3">{{ $customer->tariff ?? '—' }}</td>
                                <td class="px-4 py-3"><span class="badge {{ $customer->is_active ? 'badge-success' : 'badge-danger' }}">{{ $customer->is_active ? 'Aktif' : 'Nonaktif' }}</span></td>
                                <td class="px-4 py-3">
                                    <div class="flex justify-end gap-2">
                                        <a href="#pelanggan-{{ $customer->id }}" class="btn-ghost btn-sm">Edit</a>
                                        @include('admin.components.confirm-delete', ['action' => route('admin.electricity-customers.destroy', $customer), 'message' => 'Pelanggan beserta seluruh riwayat tagihannya akan dihapus permanen. Lanjutkan?'])
                                    </div>
                                </td>
                            </tr>
                        @empty
                            <tr><td colspan="5" class="px-4 py-8 text-center text-ink-500">Belum ada pelanggan. Tambahkan di panel di samping.</td></tr>
                        @endforelse
                    </tbody>
                </table>
            </div>
            <div class="mt-6">{{ $customers->links() }}</div>

            @foreach ($customers as $customer)
                <div class="card mt-4 p-6" id="pelanggan-{{ $customer->id }}">
                    <h2 class="font-bold">Edit: {{ $customer->name }} ({{ $customer->customer_code }})</h2>
                    <form method="POST" action="{{ route('admin.electricity-customers.update', $customer) }}" class="mt-4 grid gap-4 sm:grid-cols-4">
                        @csrf @method('PUT')
                        <div class="sm:col-span-2">
                            <label class="label">Nama <span class="text-red-600">*</span></label>
                            <input name="name" value="{{ old('name', $customer->name) }}" required minlength="3" maxlength="120" class="input">
                        </div>
                        <div>
                            <label class="label">ID Pelanggan <span class="text-red-600">*</span></label>
                            <input name="customer_code" value="{{ old('customer_code', $customer->customer_code) }}" required class="input font-mono uppercase">
                        </div>
                        <div>
                            <label class="label">Tarif/Daya</label>
                            <input name="tariff" value="{{ old('tariff', $customer->tariff) }}" maxlength="40" class="input" placeholder="mis. 1300 VA">
                        </div>
                        <div class="flex items-center gap-2 sm:col-span-2">
                            <input type="checkbox" name="is_active" value="1" id="act-{{ $customer->id }}" @checked(old('is_active', $customer->is_active)) class="h-4 w-4 rounded border-clay-300 text-forest-700">
                            <label for="act-{{ $customer->id }}" class="text-sm font-semibold">Pelanggan aktif</label>
                        </div>
                        <div class="sm:col-span-2 sm:text-right">
                            <button type="submit" class="btn-primary btn-sm"><i data-lucide="save" class="h-3.5 w-3.5"></i> Simpan</button>
                        </div>
                    </form>
                </div>
            @endforeach
        </div>

        <div class="card h-fit p-6">
            <h2 class="font-bold">Tambah Pelanggan</h2>
            <form method="POST" action="{{ route('admin.electricity-customers.store') }}" class="mt-4 space-y-4">
                @csrf
                <div>
                    <label class="label">Nama <span class="text-red-600">*</span></label>
                    <input name="name" value="{{ old('name') }}" required minlength="3" maxlength="120" class="input" @error('name') aria-invalid="true" @enderror>
                    @error('name') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                </div>
                <div>
                    <label class="label">ID Pelanggan <span class="text-red-600">*</span></label>
                    <input name="customer_code" value="{{ old('customer_code') }}" required maxlength="30" class="input font-mono uppercase">
                    @error('customer_code') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                </div>
                <div>
                    <label class="label">Tarif/Daya</label>
                    <input name="tariff" value="{{ old('tariff') }}" maxlength="40" class="input" placeholder="mis. 1300 VA">
                </div>
                <label class="flex items-center gap-2 text-sm font-semibold">
                    <input type="checkbox" name="is_active" value="1" @checked(old('is_active', true)) class="h-4 w-4 rounded border-clay-300 text-forest-700">
                    Pelanggan aktif
                </label>
                <button type="submit" class="btn-primary w-full"><i data-lucide="plus" class="h-4 w-4"></i> Tambah</button>
            </form>
            <p class="mt-4 text-xs text-ink-500">Hanya <strong>nama + ID</strong> yang disimpan — bukan KTP/alamat, untuk menjaga privasi warga.</p>
        </div>
    </div>
@endsection
