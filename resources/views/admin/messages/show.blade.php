@extends('layouts.admin')

@section('title', 'Detail Pesan')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">Detail Pesan</h1>
        <a href="{{ route('admin.messages.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <div class="card mt-6 max-w-3xl p-6">
        <dl class="grid gap-3 text-sm sm:grid-cols-2">
            <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                <dt class="text-ink-500">Nama</dt><dd class="font-semibold">{{ $message->name }}</dd>
            </div>
            <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                <dt class="text-ink-500">Waktu</dt><dd class="font-semibold">{{ indonesian_date($message->created_at, true) }}</dd>
            </div>
            <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                <dt class="text-ink-500">Email</dt><dd class="font-semibold">{{ $message->email ?? '—' }}</dd>
            </div>
            <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                <dt class="text-ink-500">Telepon</dt><dd class="font-semibold">{{ $message->phone ?? '—' }}</dd>
            </div>
        </dl>

        <p class="mt-6 text-sm font-bold text-ink-700">Perihal: {{ $message->subject ?? '(tanpa perihal)' }}</p>
        <p class="mt-3 whitespace-pre-line text-sm leading-relaxed text-ink-700">{{ $message->body }}</p>

        <div class="mt-8 flex flex-wrap gap-3">
            @if ($message->email)
                <a href="mailto:{{ $message->email }}?subject=Re: {{ rawurlencode($message->subject ?? 'Kontak website') }}" class="btn-primary"><i data-lucide="reply" class="h-4 w-4"></i> Balas via Email</a>
            @endif
            <form method="POST" action="{{ route('admin.messages.destroy', $message) }}" onsubmit="return confirm('Hapus pesan ini?')">
                @csrf @method('DELETE')
                <button type="submit" class="btn-danger"><i data-lucide="trash-2" class="h-4 w-4"></i> Hapus</button>
            </form>
        </div>
    </div>
@endsection
