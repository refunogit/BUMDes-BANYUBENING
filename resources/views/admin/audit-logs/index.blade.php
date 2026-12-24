@extends('layouts.admin')

@section('title', 'Log Audit')

@section('content')
    <h1 class="text-2xl font-extrabold">Log Audit</h1>
    <p class="mt-1 text-sm text-ink-500">Jejak aktivitas penting: login (berhasil/gagal), persetujuan statistik, perubahan &amp; penghapusan — lengkap dengan pelaku, waktu, IP, dan browser.</p>

    {{-- BSSN: pemantauan anomali berkala --}}
    <div class="mt-6 grid gap-4 lg:grid-cols-3">
        <div class="card p-5 {{ $failed24h > 10 ? 'border-red-300 bg-red-50' : ($failed24h > 3 ? 'border-amber-300 bg-amber-50' : '') }}">
            <p class="text-sm font-semibold text-ink-500">Login gagal (24 jam terakhir)</p>
            <p class="mt-1 text-3xl font-extrabold {{ $failed24h > 10 ? 'text-red-700' : ($failed24h > 3 ? 'text-amber-700' : '') }}">{{ $failed24h }}</p>
            @if ($failed24h > 10)
                <p class="mt-1 text-xs font-semibold text-red-700">Anomali: lonjakan percobaan login gagal — periksa IP di samping &amp; pertimbangkan IP whitelist.</p>
            @endif
        </div>
        <div class="card p-5">
            <p class="text-sm font-semibold text-ink-500">Login berhasil (7 hari)</p>
            <p class="mt-1 text-3xl font-extrabold text-forest-700">{{ $successfulLogins7d }}</p>
        </div>
        <div class="card p-5">
            <p class="text-sm font-semibold text-ink-500">IP terbanyak gagal login (7 hari)</p>
            @if ($suspiciousIps->isEmpty())
                <p class="mt-2 text-sm text-ink-500">Tidak ada percobaan gagal tercatat.</p>
            @else
                <ul class="mt-2 space-y-1 text-sm">
                    @foreach ($suspiciousIps as $row)
                        <li class="flex items-center justify-between gap-2">
                            <code class="rounded bg-clay-100 px-1.5 py-0.5 text-xs">{{ $row->ip_address }}</code>
                            <span class="font-semibold {{ $row->total > 10 ? 'text-red-700' : '' }}">{{ $row->total }}×</span>
                        </li>
                    @endforeach
                </ul>
            @endif
        </div>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <input name="q" value="{{ request('q') }}" type="search" placeholder="Cari aksi / deskripsi..." class="input sm:max-w-sm">
        <select name="kelompok" class="select sm:w-48" aria-label="Kelompok log">
            @foreach ($groups as $g)
                <option value="{{ $g }}" @selected($group === $g)>{{ ucfirst(str_replace('-', ' ', $g)) }}</option>
            @endforeach
        </select>
        <button type="submit" class="btn-outline shrink-0">Filter</button>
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
                    <th class="px-4 py-3">Browser</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($logs as $log)
                    <tr class="hover:bg-clay-50 {{ $log->action === 'login.failed' ? 'bg-red-50/50' : '' }}">
                        <td class="whitespace-nowrap px-4 py-3 text-xs text-ink-500">{{ indonesian_date($log->created_at, true) }}</td>
                        <td class="px-4 py-3 font-semibold">{{ $log->user?->name ?? 'Sistem/Tak dikenal' }}</td>
                        <td class="px-4 py-3"><code class="rounded bg-clay-100 px-1.5 py-0.5 text-xs">{{ $log->action }}</code></td>
                        <td class="max-w-md px-4 py-3 text-ink-700">{{ $log->description }}</td>
                        <td class="px-4 py-3 text-xs text-ink-500">{{ $log->ip_address }}</td>
                        <td class="max-w-48 truncate px-4 py-3 text-xs text-ink-500" title="{{ $log->user_agent }}">{{ $log->user_agent }}</td>
                    </tr>
                @empty
                    <tr><td colspan="6" class="px-4 py-8 text-center text-ink-500">Belum ada log.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $logs->links() }}</div>
@endsection
