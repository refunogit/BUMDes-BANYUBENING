@extends('layouts.admin')

@section('title', 'Angka Transparansi')

@section('content')
    <h1 class="text-2xl font-extrabold">Angka Transparansi</h1>
    <p class="mt-1 text-sm text-ink-500">Angka pencapaian untuk Animated Counter di beranda (Tahun Berdiri, Unit Usaha Aktif, Mitra UMKM, dst). <strong class="text-amber-700">Wajib dari data resmi BUMDes</strong> — jangan mengarang angka.</p>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        <div class="lg:col-span-2">
            <div class="card overflow-x-auto">
                <table class="w-full text-sm">
                    <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                        <tr>
                            <th class="px-4 py-3">Label</th>
                            <th class="px-4 py-3">Nilai</th>
                            <th class="px-4 py-3">Urutan</th>
                            <th class="px-4 py-3 text-right">Aksi</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-clay-200">
                        @forelse ($statistics as $statistic)
                            <tr class="hover:bg-clay-50">
                                <td class="px-4 py-3 font-semibold">{{ $statistic->label }}</td>
                                <td class="px-4 py-3">{{ number_format($statistic->nilai, 0, ',', '.') }}</td>
                                <td class="px-4 py-3">{{ $statistic->urutan }}</td>
                                <td class="px-4 py-3">
                                    <div class="flex justify-end gap-2">
                                        <a href="#vs-{{ $statistic->id }}" class="btn-ghost btn-sm">Edit</a>
                                        @include('admin.components.confirm-delete', ['action' => route('admin.village-statistics.destroy', $statistic)])
                                    </div>
                                </td>
                            </tr>
                        @empty
                            <tr><td colspan="4" class="px-4 py-8 text-center text-ink-500">Belum ada angka transparansi.</td></tr>
                        @endforelse
                    </tbody>
                </table>
            </div>

            @foreach ($statistics as $statistic)
                <div class="card mt-4 p-6" id="vs-{{ $statistic->id }}">
                    <h2 class="font-bold">Edit: {{ $statistic->label }}</h2>
                    <form method="POST" action="{{ route('admin.village-statistics.update', $statistic) }}" class="mt-4 space-y-4">
                        @csrf @method('PUT')
                        @include('admin.village-statistics._fields', ['statistic' => $statistic])
                        <button type="submit" class="btn-primary btn-sm"><i data-lucide="save" class="h-3.5 w-3.5"></i> Simpan</button>
                    </form>
                </div>
            @endforeach
        </div>

        <div class="card h-fit p-6">
            <h2 class="font-bold">Tambah Angka</h2>
            <form method="POST" action="{{ route('admin.village-statistics.store') }}" class="mt-4 space-y-4">
                @csrf
                @include('admin.village-statistics._fields')
                <button type="submit" class="btn-primary w-full"><i data-lucide="plus" class="h-4 w-4"></i> Tambah</button>
            </form>
        </div>
    </div>
@endsection
