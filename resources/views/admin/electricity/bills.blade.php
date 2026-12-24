@extends('layouts.admin')

@section('title', 'Tagihan Listrik')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Tagihan Listrik Bulanan</h1>
            <p class="mt-1 text-sm text-ink-500">Total di halaman publik = tagihan + admin bank + biaya layanan (+ denda otomatis saat tanggal 21–akhir).</p>
        </div>
        <div class="flex gap-2">
            <a href="{{ route('admin.electricity-customers.index') }}" class="btn-ghost"><i data-lucide="users" class="h-4 w-4"></i> Pelanggan</a>
            <a href="{{ route('admin.electricity-bills.reset-form') }}" class="btn-outline"><i data-lucide="refresh-cw" class="h-4 w-4"></i> Reset Bulanan</a>
        </div>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <label for="period" class="label self-center">Periode</label>
        <input type="month" id="period" name="period" value="{{ $period }}" max="{{ now()->format('Y-m') }}" class="input sm:w-44">
        <button type="submit" class="btn-outline shrink-0">Tampilkan</button>
        <p class="self-center text-xs text-ink-500">{{ $bills->count() }} tagihan tersimpan pada periode ini.</p>
    </form>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        <div class="lg:col-span-2">
            <div class="card overflow-x-auto">
                <table class="w-full text-sm">
                    <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                        <tr>
                            <th class="px-4 py-3">Pelanggan</th>
                            <th class="px-4 py-3">KWH</th>
                            <th class="px-4 py-3">Tagihan</th>
                            <th class="px-4 py-3">Admin</th>
                            <th class="px-4 py-3">Layanan</th>
                            <th class="px-4 py-3">Denda</th>
                            <th class="px-4 py-3 text-right">Aksi</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-clay-200">
                        @forelse ($bills as $bill)
                            <tr class="hover:bg-clay-50" id="bill-{{ $bill->id }}">
                                <td class="px-4 py-3">
                                    <p class="font-semibold">{{ $bill->customer?->name ?? '—' }}</p>
                                    <p class="font-mono text-xs text-ink-500">{{ $bill->customer?->customer_code }}</p>
                                </td>
                                <td class="px-4 py-3">{{ number_format($bill->usage_kwh, 0, ',', '.') }}</td>
                                <td class="px-4 py-3">Rp {{ number_format($bill->base_amount, 0, ',', '.') }}</td>
                                <td class="px-4 py-3">Rp {{ number_format($bill->admin_bank_fee, 0, ',', '.') }}</td>
                                <td class="px-4 py-3">Rp {{ number_format($bill->service_fee, 0, ',', '.') }}</td>
                                <td class="px-4 py-3">Rp {{ number_format($bill->fine_amount, 0, ',', '.') }}</td>
                                <td class="px-4 py-3">
                                    <div class="flex justify-end gap-2">
                                        <a href="#edit-bill-{{ $bill->id }}" class="btn-ghost btn-sm">Edit</a>
                                        @include('admin.components.confirm-delete', ['action' => route('admin.electricity-bills.destroy', $bill)])
                                    </div>
                                </td>
                            </tr>
                        @empty
                            <tr><td colspan="7" class="px-4 py-8 text-center text-ink-500">Belum ada tagihan pada periode {{ $period }}. Tambahkan di panel di samping.</td></tr>
                        @endforelse
                    </tbody>
                </table>
            </div>

            @foreach ($bills as $bill)
                <div class="card mt-4 p-6" id="edit-bill-{{ $bill->id }}">
                    <h2 class="font-bold">Edit tagihan: {{ $bill->customer?->name }} ({{ $bill->period }})</h2>
                    <form method="POST" action="{{ route('admin.electricity-bills.update', $bill) }}" class="mt-4 grid gap-4 sm:grid-cols-6">
                        @csrf @method('PUT')
                        <div><label class="label">KWH</label><input name="usage_kwh" type="number" min="0" value="{{ old('usage_kwh', $bill->usage_kwh) }}" class="input"></div>
                        <div><label class="label">Tagihan</label><input name="base_amount" type="number" min="0" value="{{ old('base_amount', $bill->base_amount) }}" class="input"></div>
                        <div><label class="label">Admin Bank</label><input name="admin_bank_fee" type="number" min="0" value="{{ old('admin_bank_fee', $bill->admin_bank_fee) }}" class="input"></div>
                        <div><label class="label">Layanan</label><input name="service_fee" type="number" min="0" value="{{ old('service_fee', $bill->service_fee) }}" class="input"></div>
                        <div><label class="label">Denda</label><input name="fine_amount" type="number" min="0" value="{{ old('fine_amount', $bill->fine_amount) }}" class="input"></div>
                        <div class="flex items-end"><button type="submit" class="btn-primary btn-sm w-full"><i data-lucide="save" class="h-3.5 w-3.5"></i> Simpan</button></div>
                    </form>
                </div>
            @endforeach
        </div>

        <div class="card h-fit p-6">
            <h2 class="font-bold">Input Tagihan</h2>
            <p class="mt-1 text-xs text-ink-500">Pilih pelanggan yang sudah terdaftar — bila tagihan periode ini sudah ada, otomatis ditimpa.</p>
            <form method="POST" action="{{ route('admin.electricity-bills.store') }}" class="mt-4 space-y-3">
                @csrf
                <div>
                    <label class="label">Pelanggan <span class="text-red-600">*</span></label>
                    <select name="electricity_customer_id" required class="select" aria-required="true">
                        <option value="">— pilih —</option>
                        @foreach ($customers as $customer)
                            <option value="{{ $customer->id }}">{{ $customer->name }} ({{ $customer->customer_code }})</option>
                        @endforeach
                    </select>
                </div>
                <div class="grid grid-cols-2 gap-3">
                    <div>
                        <label class="label">Periode <span class="text-red-600">*</span></label>
                        <input type="month" name="period" value="{{ $period }}" required class="input">
                    </div>
                    <div>
                        <label class="label">Pemakaian (KWH) <span class="text-red-600">*</span></label>
                        <input type="number" name="usage_kwh" min="0" required class="input">
                    </div>
                </div>
                <div class="grid grid-cols-2 gap-3">
                    <div>
                        <label class="label">Tagihan Listrik (Rp) <span class="text-red-600">*</span></label>
                        <input type="number" name="base_amount" min="0" required class="input">
                    </div>
                    <div>
                        <label class="label">Denda (Rp)</label>
                        <input type="number" name="fine_amount" min="0" value="0" class="input">
                    </div>
                </div>
                <div class="grid grid-cols-2 gap-3">
                    <div>
                        <label class="label">Admin Bank (Rp)</label>
                        <input type="number" name="admin_bank_fee" min="0" value="{{ $defaults['admin_bank'] }}" class="input">
                    </div>
                    <div>
                        <label class="label">Biaya Layanan (Rp)</label>
                        <input type="number" name="service_fee" min="0" value="{{ $defaults['service_fee'] }}" class="input">
                    </div>
                </div>
                <button type="submit" class="btn-primary w-full"><i data-lucide="save" class="h-4 w-4"></i> Simpan Tagihan</button>
                <p class="text-xs text-ink-500">Nilai admin bank & biaya layanan bawaan dapat diubah di <a class="font-semibold underline" href="{{ route('admin.settings.index') }}">Pengaturan</a>.</p>
            </form>
        </div>
    </div>
@endsection
