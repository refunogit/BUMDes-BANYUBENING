@extends('layouts.admin')

@section('title', $statistic->exists ? 'Edit Statistik' : 'Input Statistik')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">{{ $statistic->exists ? 'Edit Statistik' : 'Input Statistik Baru' }}</h1>
            @if ($statistic->exists)
                <p class="mt-1 text-sm text-ink-500">
                    Status saat ini:
                    <span class="{{ ['approved' => 'badge-success', 'submitted' => 'badge-warning', 'rejected' => 'badge-danger', 'draft' => 'badge-neutral', 'withdrawn' => 'badge-info'][$statistic->status->value] }}">{{ $statistic->status->label() }}</span>
                    · Versi {{ $statistic->version }}
                </p>
            @endif
        </div>
        <a href="{{ route('admin.statistics.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    @if ($statistic->exists && $statistic->status->value === 'approved')
        <div class="mt-6 rounded-xl border border-ocean-200 bg-ocean-50 px-4 py-3 text-sm text-ocean-900">
            <strong>Cara kerja versi:</strong> data ini sudah tampil publik. Perubahan yang disimpan akan menjadi <em>versi baru (draft)</em> — versi lama tetap tampil publik sampai versi baru disetujui.
        </div>
    @endif

    @if ($statistic->exists && $statistic->rejection_reason)
        <div class="mt-6 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            <strong>Ditolak:</strong> {{ $statistic->rejection_reason }}
        </div>
    @endif

    <form method="POST" action="{{ $statistic->exists ? route('admin.statistics.update', $statistic) : route('admin.statistics.store') }}" class="mt-6 max-w-3xl">
        @csrf
        @if ($statistic->exists) @method('PUT') @endif

        <div class="card space-y-5 p-6">
            <div>
                <label for="unit_id" class="label">Unit Usaha <span class="text-red-600">*</span></label>
                <select id="unit_id" name="unit_id" required class="select" aria-required="true">
                    <option value="">— Pilih unit —</option>
                    @foreach ($units as $unit)
                        <option value="{{ $unit->id }}" @selected(old('unit_id', $statistic->unit_id) == $unit->id)>{{ $unit->name }}</option>
                    @endforeach
                </select>
            </div>

            <div class="grid gap-4 sm:grid-cols-2">
                <div>
                    <label for="period_type" class="label">Jenis Periode <span class="text-red-600">*</span></label>
                    <select id="period_type" name="period_type" class="select" aria-required="true">
                        <option value="monthly" @selected(old('period_type', $statistic->period_type) === 'monthly')>Bulanan</option>
                        <option value="yearly" @selected(old('period_type', $statistic->period_type) === 'yearly')>Tahunan</option>
                    </select>
                </div>
                <div>
                    <label for="period" class="label">Periode <span class="text-red-600">*</span></label>
                    <input id="period" name="period" value="{{ old('period', $statistic->period) }}" required pattern="\d{4}(-\d{2})?" placeholder="2026-03 (bulanan) atau 2026 (tahunan)" class="input" aria-required="true" aria-describedby="period-help">
                    <p id="period-help" class="mt-2 text-xs text-ink-500">Bulanan: YYYY-MM · Tahunan: YYYY.</p>
                </div>
            </div>

            <fieldset class="rounded-xl border border-clay-200 p-4">
                <legend class="px-2 text-sm font-bold text-ink-700">Angka Keuangan (Rupiah)</legend>
                <div class="grid gap-4 sm:grid-cols-3">
                    <div>
                        <label for="omzet" class="label">Omzet <span class="text-red-600">*</span></label>
                        <input id="omzet" name="omzet" type="number" min="0" step="0.01" value="{{ old('omzet', $statistic->omzet) }}" required class="input" aria-required="true">
                    </div>
                    <div>
                        <label for="revenue" class="label">Pendapatan <span class="text-red-600">*</span></label>
                        <input id="revenue" name="revenue" type="number" min="0" step="0.01" value="{{ old('revenue', $statistic->revenue) }}" required class="input" aria-required="true">
                    </div>
                    <div>
                        <label for="profit" class="label">Laba</label>
                        <input id="profit" name="profit" type="number" min="0" step="0.01" value="{{ old('profit', $statistic->profit) }}" class="input">
                    </div>
                </div>
            </fieldset>

            <div>
                <label for="notes" class="label">Catatan internal</label>
                <textarea id="notes" name="notes" rows="3" maxlength="1000" class="textarea min-h-16">{{ old('notes', $statistic->notes) }}</textarea>
            </div>
        </div>

        <div class="mt-6 flex flex-wrap gap-3">
            <button type="submit" class="btn-primary"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
            @if ($statistic->exists && in_array($statistic->status->value, ['draft', 'rejected']))
                <p class="inline-flex items-center text-sm text-ink-500">
                    Setelah disimpan, ajukan untuk persetujuan melalui tombol <strong class="mx-1">Ajukan</strong> pada daftar statistik.
                </p>
            @endif
        </div>
    </form>
@endsection
