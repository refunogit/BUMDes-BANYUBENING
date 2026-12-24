@extends('layouts.admin')

@section('title', 'Detail Pengaduan')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">{{ $complaint->kode_tiket }}</h1>
            <p class="mt-1 text-sm text-ink-500">Diterima {{ indonesian_date($complaint->created_at, true) }} · IP {{ $complaint->ip_address ?? '—' }}</p>
        </div>
        <a href="{{ route('admin.complaints.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        <div class="card p-6 lg:col-span-2">
            <h2 class="font-bold">Detail Pelapor &amp; Pengaduan</h2>
            <dl class="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                <div class="rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-xs text-ink-500">Nama</dt>
                    <dd class="font-semibold">{{ $complaint->nama_pelapor }}</dd>
                </div>
                <div class="rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-xs text-ink-500">Kontak</dt>
                    <dd class="font-semibold">{{ $complaint->kontak_pelapor }}</dd>
                </div>
                <div class="rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-xs text-ink-500">Kategori</dt>
                    <dd class="font-semibold">{{ $complaint->kategori_aduan->label() }}</dd>
                </div>
                <div class="rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-xs text-ink-500">Status</dt>
                    <dd><span class="badge {{ ['menunggu' => 'badge-warning', 'diproses' => 'badge-info', 'selesai' => 'badge-success'][$complaint->status->value] }}">{{ $complaint->status->label() }}</span></dd>
                </div>
            </dl>

            <p class="mt-5 text-sm font-bold text-ink-700">Isi pengaduan:</p>
            <p class="mt-2 whitespace-pre-line rounded-xl bg-clay-50 p-4 text-sm leading-relaxed text-ink-700">{{ $complaint->isi_aduan }}</p>

            @if ($complaint->lampiran_foto_path)
                <div class="mt-5">
                    <p class="text-sm font-bold text-ink-700">Lampiran foto:</p>
                    <a href="{{ FileUpload::url($complaint->lampiran_foto_path) }}" target="_blank" rel="noopener">
                        <img src="{{ FileUpload::url($complaint->lampiran_foto_path) }}" alt="Lampiran pengaduan" class="mt-2 max-h-64 rounded-xl border border-clay-200 object-contain">
                    </a>
                </div>
            @endif
        </div>

        <div class="card p-6">
            <h2 class="font-bold">Tindak Lanjut</h2>
            <form method="POST" action="{{ route('admin.complaints.update', $complaint) }}" class="mt-4 space-y-4">
                @csrf @method('PUT')
                <div>
                    <label for="status" class="label">Status <span class="text-red-600">*</span></label>
                    <select id="status" name="status" required class="select" aria-required="true">
                        @foreach ($statuses as $status)
                            <option value="{{ $status->value }}" @selected($complaint->status === $status)>{{ $status->label() }}</option>
                        @endforeach
                    </select>
                    @error('status') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                </div>
                <div>
                    <label for="balasan_admin" class="label">Balasan resmi <span class="font-normal text-ink-500">(tampil di pelacakan publik)</span></label>
                    <textarea id="balasan_admin" name="balasan_admin" rows="5" maxlength="2000" class="textarea">{{ old('balasan_admin', $complaint->balasan_admin) }}</textarea>
                    @error('balasan_admin') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                </div>
                <button type="submit" class="btn-primary w-full"><i data-lucide="save" class="h-4 w-4"></i> Simpan Tindak Lanjut</button>
            </form>
            <p class="mt-3 text-xs text-ink-500">Setelah disimpan, warga dapat melihat status &amp; balasan dengan kode tiket di halaman publik.</p>
        </div>
    </div>
@endsection
