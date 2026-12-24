@extends('layouts.admin')

@section('title', 'Log Audit')

@section('content')
    <h1 class="text-2xl font-extrabold">Log Audit</h1>
    <p class="mt-1 text-sm text-ink-500">Jejak aktivitas penting: login, persetujuan statistik, perubahan &amp; penghapusan.</p>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <input name="q" value="{{ request('q') }}" type="search" placeholder="Cari aksi / deskripsi..." class="input sm:max-w-sm">
        <button type="submit" class="btn-outline shrink-0">Cari</button>
    </form>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Waktu</th>
                    <th class="px-4 py-3">Pengguna</th>
                    <th class="px-4 py-3">Aksi</th>
                    <th class="px-4 py-3">Deskripsi</th>
                    <th class="px-4 py-3">IP</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($logs as $log)
                    <tr class="hover:bg-clay-50">
                        <td class="whitespace-nowrap px-4 py-3 text-xs text-ink-500">{{ indonesian_date($log->created_at, true) }}</td>
                        <td class="px-4 py-3 font-semibold">{{ $log->user?->name ?? 'Sistem' }}</td>
                        <td class="px-4 py-3"><code class="rounded bg-clay-100 px-1.5 py-0.5 text-xs">{{ $log->action }}</code></td>
                        <td class="max-w-md px-4 py-3 text-ink-700">{{ $log->description }}</td>
                        <td class="px-4 py-3 text-xs text-ink-500">{{ $log->ip_address }}</td>
                    </tr>
                @empty
                    <tr><td colspan="5" class="px-4 py-8 text-center text-ink-500">Belum ada log.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $logs->links() }}</div>
@endsection
