@extends('layouts.admin')

@section('title', 'Layanan & FAQ')

@section('content')
    <h1 class="text-2xl font-extrabold">Layanan &amp; FAQ</h1>
    <p class="mt-1 text-sm text-ink-500">Ketentuan layanan (sewa peralatan, PAMSIMAS, kemitraan) — tampil sebagai accordion di halaman publik /layanan.</p>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        <div class="lg:col-span-2">
            <div class="card divide-y divide-clay-200">
                @forelse ($faqs as $faq)
                    <div class="p-4" id="faq-{{ $faq->id }}">
                        <div class="flex items-start justify-between gap-3">
                            <p class="font-semibold">{{ $faq->pertanyaan }}</p>
                            <div class="flex shrink-0 gap-2">
                                <a href="#faq-{{ $faq->id }}" class="btn-ghost btn-sm" title="Edit">Edit</a>
                                @include('admin.components.confirm-delete', ['action' => route('admin.faqs.destroy', $faq)])
                            </div>
                        </div>
                        <form method="POST" action="{{ route('admin.faqs.update', $faq) }}" class="mt-4 space-y-3">
                            @csrf @method('PUT')
                            @include('admin.faqs._fields', ['faq' => $faq])
                            <button type="submit" class="btn-primary btn-sm"><i data-lucide="save" class="h-3.5 w-3.5"></i> Simpan</button>
                        </form>
                    </div>
                @empty
                    <p class="p-8 text-center text-sm text-ink-500">Belum ada FAQ. Tambahkan di panel di samping.</p>
                @endforelse
            </div>
        </div>

        <div class="card h-fit p-6">
            <h2 class="font-bold">Tambah FAQ</h2>
            <form method="POST" action="{{ route('admin.faqs.store') }}" class="mt-4 space-y-4">
                @csrf
                @include('admin.faqs._fields')
                <button type="submit" class="btn-primary w-full"><i data-lucide="plus" class="h-4 w-4"></i> Tambah</button>
            </form>
        </div>
    </div>
@endsection
