@extends('layouts.admin')

@section('title', 'Laporan Keuangan')

@php
    $groupsByType = [
        'laba_rugi' => ['pendapatan' => 'Pendapatan', 'beban' => 'Beban Operasional'],
        'arus_kas' => ['kas_masuk' => 'Arus Kas Masuk', 'kas_keluar' => 'Arus Kas Keluar'],
        'neraca' => ['aset' => 'ASET (AKTIVA)', 'kewajiban' => 'KEWAJIBAN (UTANG)', 'ekuitas' => 'EKUITAS (MODAL)'],
        'perubahan_modal' => ['modal' => 'Perubahan Modal'],
    ];
@endphp

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Laporan Keuangan</h1>
            <p class="mt-1 text-sm text-ink-500">Data infografis keuangan di publik (dengan animasi). Angka wajib dari laporan resmi BUMDes — bukan perkiraan.</p>
        </div>
        <div class="flex flex-col items-end gap-2">
            <a href="{{ route('admin.finance.download', ['period' => $period]) }}" target="_blank" class="btn-primary"><i data-lucide="download" class="h-4 w-4"></i> Unduh / Cetak PDF</a>
            {{-- Sakelar tombol unduh di publik (ON = tombol terlihat pengunjung, OFF = seakan tidak pernah ada) --}}
            <a href="{{ route('admin.settings.index') }}"
               class="inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-bold ring-1 {{ setting('infographic_download_enabled') === '1' ? 'bg-emerald-50 text-emerald-800 ring-emerald-300' : 'bg-clay-100 text-ink-500 ring-clay-200' }}">
                <span class="h-2 w-2 rounded-full {{ setting('infographic_download_enabled') === '1' ? 'bg-emerald-500' : 'bg-ink-400' }}" aria-hidden="true"></span>
                Tombol Unduh di Publik: {{ setting('infographic_download_enabled') === '1' ? 'ON' : 'OFF' }} — ubah di Pengaturan
            </a>
        </div>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <label for="period" class="label self-center">Periode</label>
        <input type="month" id="period" name="period" value="{{ $period }}" class="input sm:w-44">
        <button type="submit" class="btn-outline shrink-0">Tampilkan</button>
        @if (count($periods) > 0)
            <p class="self-center text-xs text-ink-500">Periode tersimpan: {{ implode(', ', $periods) }}</p>
        @endif
    </form>

    @foreach ($reportTypes as $type)
        <div class="mt-8">
            <h2 class="font-heading text-lg font-extrabold text-forest-800">{{ $type->label() }} — {{ $period }}</h2>

            @if (($rows[$type->value] ?? collect())->isNotEmpty())
                <div class="card mt-3 overflow-x-auto">
                    <table class="w-full text-sm">
                        <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                            <tr>
                                <th class="px-4 py-3">Grup</th>
                                <th class="px-4 py-3">Uraian</th>
                                <th class="px-4 py-3 text-right">Jumlah (Rp)</th>
                                <th class="px-4 py-3">Jenis</th>
                                <th class="px-4 py-3 text-right">Aksi</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-clay-200">
                            @foreach ($rows[$type->value] as $row)
                                <tr class="hover:bg-clay-50">
                                    <td class="px-4 py-3 text-xs text-ink-500">{{ $row->item_group ?? '—' }}</td>
                                    <td class="px-4 py-3 font-semibold">{{ $row->label }}</td>
                                    <td class="px-4 py-3 text-right font-mono">{{ $row->amount === null ? '—' : number_format($row->amount, 0, ',', '.') }}</td>
                                    <td class="px-4 py-3"><span class="badge {{ $row->is_total ? 'badge-success' : 'badge-neutral' }}">{{ $row->is_total ? 'Subtotal/Total' : 'Baris' }}</span></td>
                                    <td class="px-4 py-3">
                                        <div class="flex justify-end gap-2">
                                            <a href="#finance-{{ $row->id }}" class="btn-ghost btn-sm">Edit</a>
                                            @include('admin.components.confirm-delete', ['action' => route('admin.finance.destroy', $row)])
                                        </div>
                                    </td>
                                </tr>
                            @endforeach
                        </tbody>
                    </table>
                </div>
            @else
                <p class="card mt-3 p-4 text-sm text-ink-500">Belum ada baris untuk laporan ini pada periode {{ $period }}.</p>
            @endif

            {{-- Form tambah baris --}}
            <div class="card mt-3 p-5">
                <form method="POST" action="{{ route('admin.finance.store') }}" class="grid gap-3 sm:grid-cols-7">
                    @csrf
                    <input type="hidden" name="period" value="{{ $period }}">
                    <input type="hidden" name="report_type" value="{{ $type->value }}">
                    <div class="sm:col-span-2">
                        <label class="label">Grup</label>
                        <select name="item_group" class="select">
                            <option value="">— tanpa grup —</option>
                            @foreach (($groupsByType[$type->value] ?? []) as $gKey => $gLabel)
                                <option value="{{ $gKey }}">{{ $gLabel }}</option>
                            @endforeach
                        </select>
                    </div>
                    <div class="sm:col-span-2">
                        <label class="label">Uraian <span class="text-red-600">*</span></label>
                        <input name="label" required maxlength="150" class="input" placeholder="mis. Pendapatan Usaha">
                    </div>
                    <div>
                        <label class="label">Jumlah</label>
                        <input name="amount" type="number" class="input" placeholder="Rp">
                    </div>
                    <div>
                        <label class="label">Jenis</label>
                        <select name="is_total" class="select">
                            <option value="0">Baris biasa</option>
                            <option value="1">Subtotal/Total</option>
                        </select>
                    </div>
                    <div class="flex items-end">
                        <button type="submit" class="btn-primary btn-sm w-full"><i data-lucide="plus" class="h-3.5 w-3.5"></i> Tambah</button>
                    </div>
                </form>
            </div>

            {{-- Form edit baris yang ada --}}
            @foreach ($rows[$type->value] ?? collect() as $row)
                <div class="card mt-3 p-5" id="finance-{{ $row->id }}">
                    <form method="POST" action="{{ route('admin.finance.update', $row) }}" class="grid gap-3 sm:grid-cols-7">
                        @csrf @method('PUT')
                        <input type="hidden" name="period" value="{{ $period }}">
                        <input type="hidden" name="report_type" value="{{ $row->report_type }}">
                        <div class="sm:col-span-2">
                            <label class="label">Grup</label>
                            <select name="item_group" class="select">
                                <option value="">— tanpa grup —</option>
                                @foreach (($groupsByType[$type->value] ?? []) as $gKey => $gLabel)
                                    <option value="{{ $gKey }}" @selected($row->item_group === $gKey)>{{ $gLabel }}</option>
                                @endforeach
                            </select>
                        </div>
                        <div class="sm:col-span-2">
                            <label class="label">Uraian</label>
                            <input name="label" required maxlength="150" value="{{ old('label', $row->label) }}" class="input">
                        </div>
                        <div>
                            <label class="label">Jumlah</label>
                            <input name="amount" type="number" value="{{ old('amount', $row->amount) }}" class="input">
                        </div>
                        <div>
                            <label class="label">Jenis</label>
                            <select name="is_total" class="select">
                                <option value="0" @selected(! $row->is_total)>Baris biasa</option>
                                <option value="1" @selected($row->is_total)>Subtotal/Total</option>
                            </select>
                        </div>
                        <div class="flex items-end">
                            <button type="submit" class="btn-primary btn-sm w-full"><i data-lucide="save" class="h-3.5 w-3.5"></i> Simpan</button>
                        </div>
                    </form>
                </div>
            @endforeach
        </div>
    @endforeach

    {{-- Catatan atas laporan keuangan --}}
    <div class="mt-8">
        <h2 class="font-heading text-lg font-extrabold text-forest-800">Catatan atas Laporan Keuangan — {{ $period }}</h2>
        <div class="mt-3 grid gap-4 lg:grid-cols-2">
            @forelse ($notes as $note)
                <div class="card p-5" id="note-{{ $note->id }}">
                    <div class="flex items-start justify-between gap-3">
                        <h3 class="font-bold">{{ $note->title }}</h3>
                        @include('admin.components.confirm-delete', ['action' => route('admin.finance-notes.destroy', $note)])
                    </div>
                    <form method="POST" action="{{ route('admin.finance-notes.update', $note) }}" class="mt-3 space-y-3">
                        @csrf @method('PUT')
                        <input type="hidden" name="period" value="{{ $period }}">
                        <input name="title" value="{{ old('title', $note->title) }}" required maxlength="150" class="input" aria-label="Judul catatan">
                        <textarea name="description" rows="3" required class="textarea" aria-label="Isi catatan">{{ old('description', $note->description) }}</textarea>
                        <button type="submit" class="btn-primary btn-sm"><i data-lucide="save" class="h-3.5 w-3.5"></i> Simpan</button>
                    </form>
                </div>
            @empty
                <p class="card p-4 text-sm text-ink-500">Belum ada catatan untuk periode ini.</p>
            @endforelse
        </div>
        <div class="card mt-4 p-5">
            <h3 class="font-bold">Tambah Catatan</h3>
            <form method="POST" action="{{ route('admin.finance-notes.store') }}" class="mt-3 grid gap-3 sm:grid-cols-5">
                @csrf
                <input type="hidden" name="period" value="{{ $period }}">
                <input name="title" required maxlength="150" class="input sm:col-span-2" placeholder="Judul catatan (mis. Kebijakan Akuntansi)" aria-label="Judul catatan baru">
                <input name="description" required class="input sm:col-span-2" placeholder="Penjelasan singkat" aria-label="Isi catatan baru">
                <button type="submit" class="btn-primary btn-sm"><i data-lucide="plus" class="h-3.5 w-3.5"></i> Tambah</button>
            </form>
        </div>
    </div>
@endsection
