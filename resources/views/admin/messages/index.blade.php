@extends('layouts.admin')

@section('title', 'Pesan')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">Pesan Masuk</h1>
        <a href="{{ route('admin.messages.index', array_filter(['unread' => request('unread') ? null : 1])) }}" class="btn-outline btn-sm">
            {{ request('unread') ? 'Tampilkan semua' : 'Hanya belum dibaca' }}
        </a>
    </div>

    <div class="card mt-6 divide-y divide-clay-200">
        @forelse ($messages as $message)
            <a href="{{ route('admin.messages.show', $message) }}" class="flex items-center gap-4 p-4 transition-colors hover:bg-clay-50">
                <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full {{ $message->isUnread() ? 'bg-forest-100 text-forest-700' : 'bg-clay-100 text-ink-500' }}">
                    <i data-lucide="mail" class="h-4 w-4"></i>
                </span>
                <div class="min-w-0 flex-1">
                    <p class="font-semibold {{ $message->isUnread() ? '' : 'text-ink-500' }}">{{ $message->name }} — {{ $message->subject ?? '(tanpa perihal)' }}</p>
                    <p class="truncate text-xs text-ink-500">{{ $message->email }} · {{ indonesian_date($message->created_at, true) }}</p>
                </div>
                @if ($message->isUnread()) <span class="badge-danger shrink-0">Baru</span> @endif
            </a>
        @empty
            <p class="p-8 text-center text-sm text-ink-500">Belum ada pesan.</p>
        @endforelse
    </div>
    <div class="mt-6">{{ $messages->links() }}</div>
@endsection
