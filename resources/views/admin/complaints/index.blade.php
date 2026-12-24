@extends('layouts.admin')

@section('title', 'Pengaduan')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Pengaduan &amp; Aspirasi</h1>
            <p class="mt-1 text-sm text-ink-500">Balasan resmi tampil di halaman pelacakan publik warga.</p>
        </div>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <input name="q" value="{{ request('q') }}" type="search" placeholder="Cari kode tiket / nama..." class="input sm:max-w-xs">
        <select name="status" class="select sm:w-52">
            <option value="">Semua status</option>
            @foreach ($statuses as $status)
                <option value="{{ $status->value }}" @selected(request('status') === $status->value)>{{ $status->label() }}</option>
            @endforeach
        </select>
        <button type="submit" class="btn-outline shrink-0">Filter</button>
    </form>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Tiket</th>
                    <th class="px-4 py-3">Pelapor</th>
                    <th class="px-4 py-3">Kategori</th>
                    <th class="px-4 py-3">Status</th>
                    <th class="px-4 py-3">Waktu</th>
                    <th class="px-4 py-3 text-right">Aksi</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($complaints as $complaint)
                    <tr class="hover:bg-clay-50">
                        <td class="whitespace-nowrap px-4 py-3 font-mono font-semibold">{{ $complaint->kode_tiket }}</td>
                        <td class="max-w-48 truncate px-4 py-3">
                            <p class="font-semibold">{{ $complaint->nama_pelapor }}</p>
                            <p class="truncate text-xs text-ink-500">{{ $complaint->kontak_pelapor }}</p>
                        </td>
                        <td class="px-4 py-3">{{ $complaint->kategori_aduan->label() }}</td>
                        <td class="px-4 py-3"><span class="badge {{ ['menunggu' => 'badge-warning', 'diproses' => 'badge-info', 'selesai' => 'badge-success'][$complaint->status->value] }}">{{ $complaint->status->label() }}</span></td>
                        <td class="whitespace-nowrap px-4 py-3 text-xs text-ink-500">{{ indonesian_date($complaint->created_at, true) }}</td>
                        <td class="px-4 py-3">
                            <div class="flex justify-end gap-2">
                                <a href="{{ route('admin.complaints.show', $complaint) }}" class="btn-outline btn-sm">Balas</a>
                                @include('admin.components.confirm-delete', ['action' => route('admin.complaints.destroy', $complaint)])
                            </div>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="6" class="px-4 py-8 text-center text-ink-500">Belum ada pengaduan.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $complaints->links() }}</div>
@endsection
