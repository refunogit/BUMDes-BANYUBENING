@extends('layouts.admin')

@section('title', 'Layanan Digital')

@section('content')
    <h1 class="text-2xl font-extrabold">Layanan Digital</h1>
    <p class="mt-1 text-sm text-ink-500">
        Daftar layanan pembayaran di loket BUMDes yang tampil sebagai katalog di beranda &amp; halaman Layanan:
        listrik PLN &amp; token, PDAM, pulsa/paket data, e-wallet, BPJS, internet/TV kabel, top up game, pajak PBB, dll.
        Sifatnya <strong>informasi</strong> — bukan transaksi online; warga dilayani di loket BUMDes.
    </p>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        <div class="lg:col-span-2">
            <div class="card divide-y divide-clay-200">
                @forelse ($services as $service)
                    <div class="p-4" id="digital-service-{{ $service->id }}">
                        <div class="flex items-start justify-between gap-3">
                            <div class="flex min-w-0 items-start gap-3">
                                <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl {{ $service->categoryEnum()->iconClass() }}" aria-hidden="true">
                                    <i data-lucide="{{ $service->categoryEnum()->icon() }}" class="h-5 w-5"></i>
                                </span>
                                <div class="min-w-0">
                                    <p class="font-semibold">
                                        {{ $service->name }}
                                        <span class="badge {{ $service->is_active ? 'badge-success' : 'badge-neutral' }} ml-1">{{ $service->is_active ? 'Tampil' : 'Sembunyi' }}</span>
                                        @if ($service->is_popular) <span class="badge badge-warning ml-1">Populer</span> @endif
                                        <span class="badge {{ $service->is_available ? 'badge-info' : 'badge-warning' }} ml-1">{{ $service->is_available ? 'Tersedia' : 'Belum Tersedia' }}</span>
                                    </p>
                                    <p class="mt-0.5 text-xs text-ink-500">{{ $service->categoryEnum()->label() }} @if ($service->operators) · {{ $service->operators }} @endif @if ($service->price_note) · {{ $service->price_note }} @endif</p>
                                </div>
                            </div>
                            <div class="flex shrink-0 gap-2">
                                <a href="#digital-service-{{ $service->id }}" class="btn-ghost btn-sm">Edit</a>
                                @include('admin.components.confirm-delete', ['action' => route('admin.digital-services.destroy', $service)])
                            </div>
                        </div>
                        <form method="POST" action="{{ route('admin.digital-services.update', $service) }}" class="mt-4 space-y-4">
                            @csrf @method('PUT')
                            @include('admin.digital-services._fields', ['fieldService' => $service])
                            <button type="submit" class="btn-primary btn-sm"><i data-lucide="save" class="h-3.5 w-3.5"></i> Simpan</button>
                        </form>
                    </div>
                @empty
                    <p class="p-8 text-center text-sm text-ink-500">Belum ada layanan digital. Tambahkan di panel di samping.</p>
                @endforelse
            </div>
        </div>

        <div class="card h-fit p-6">
            <h2 class="font-bold">Tambah Layanan</h2>
            <form method="POST" action="{{ route('admin.digital-services.store') }}" class="mt-4 space-y-4">
                @csrf
                @include('admin.digital-services._fields')
                <button type="submit" class="btn-primary w-full"><i data-lucide="plus" class="h-4 w-4"></i> Tambah</button>
            </form>
        </div>
    </div>
@endsection
