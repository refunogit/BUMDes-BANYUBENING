@extends('layouts.admin')

@section('title', 'Dashboard')

@section('content')
    <h1 class="text-2xl font-extrabold">Dashboard</h1>
    <p class="mt-1 text-sm text-ink-500">Ringkasan pengelolaan konten & statistik {{ setting('site_name', 'BUMDes') }}.</p>

    {{-- BSSN: indikator siklus hidup PHP server --}}
    @php($php = $phpLifecycle)
    @if ($php['status'] === 'eol')
        @php($phpBg = 'border-red-300 bg-red-50'); @php($phpText = 'text-red-800'); @php($phpIcon = 'shield-alert')
        @php($phpMsg = 'PHP '.$php['version'].' sudah End-of-Life sejak '.indonesian_date(\Carbon\Carbon::parse($php['support_end'])).' — tidak lagi menerima patch keamanan. SEGERA naikkan versi PHP ke 8.3+ di panel hosting (cPanel/hPanel).')
    @elseif ($php['status'] === 'expiring')
        @php($phpBg = 'border-amber-300 bg-amber-50'); @php($phpText = 'text-amber-800'); @php($phpIcon = 'clock')
        @php($phpMsg = 'PHP '.$php['version'].' akan berakhir dukungannya '.indonesian_date(\Carbon\Carbon::parse($php['support_end'])).' (± '.$php['days_left'].' hari). Rencanakan pembaruan ke PHP 8.3+ di panel hosting.')
    @elseif ($php['status'] === 'supported')
        @php($phpBg = 'border-forest-200 bg-forest-50'); @php($phpText = 'text-forest-800'); @php($phpIcon = 'shield-check')
        @php($phpMsg = 'PHP '.$php['version'].' masih aktif didukung sampai '.indonesian_date(\Carbon\Carbon::parse($php['support_end'])).'.')
    @else
        @php($phpBg = 'border-clay-200 bg-clay-50'); @php($phpText = 'text-ink-700'); @php($phpIcon = 'help-circle')
        @php($phpMsg = 'Versi PHP '.$php['version'].' tidak dikenal pada tabel dukungan aplikasi. Pastikan server memakai cabang PHP yang masih aktif (8.3+).')
    @endif
    <div class="mt-4 flex items-start gap-3 rounded-xl border px-4 py-3 text-sm {{ $phpBg.' '.$phpText }}" role="status">
        <i data-lucide="{{ $phpIcon }}" class="mt-0.5 h-4.5 w-4.5 shrink-0" aria-hidden="true"></i>
        <p><strong>Siklus hidup PHP:</strong> {{ $phpMsg }}</p>
    </div>

    {{-- Kalender otomatis tema hari besar: status berjalan real-time --}}
    <div class="mt-3 flex flex-wrap items-center gap-3 rounded-xl border px-4 py-3 text-sm {{ ($season['theme'] ?? null) ? 'border-emerald-300 bg-emerald-50 text-emerald-900' : 'border-clay-200 bg-white text-ink-700' }}" role="status">
        <i data-lucide="{{ ($season['theme'] ?? null) ? 'party-popper' : 'sun' }}" class="h-4.5 w-4.5 shrink-0" aria-hidden="true"></i>
        <p>
            <strong>Tema otomatis hari besar:</strong>
            @if (($season['blocked'] ?? false))
                Status saat ini: Tampilan Normal (Default) — {{ $season['detected'] }} terdeteksi tetapi sakelar utama OFF.
            @elseif ($season['theme'])
                Status saat ini: <strong>{{ $season['label'] }}</strong> aktif otomatis @if ($season['ends_at']) hingga {{ indonesian_date($season['ends_at']) }} @endif, lalu kembali Default sendiri.
            @else
                Status saat ini: Tampilan Normal (Default) — tanpa banner hari besar.
            @endif
        </p>
        <a href="{{ route('admin.settings.index') }}" class="ml-auto shrink-0 text-xs font-bold text-forest-700 underline underline-offset-2">Atur sakelar &amp; ucapan →</a>
    </div>

    {{-- Kartu ringkasan --}}
    <div class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div class="card p-5">
            <p class="text-sm font-semibold text-ink-500">Unit Usaha</p>
            <p class="mt-1 text-3xl font-extrabold text-forest-700">{{ $totalUnits }}</p>
        </div>
        <div class="card p-5">
            <p class="text-sm font-semibold text-ink-500">Produk Katalog</p>
            <p class="mt-1 text-3xl font-extrabold text-ocean-700">{{ $totalProducts }}</p>
        </div>
        <div class="card p-5">
            <p class="text-sm font-semibold text-ink-500">Informasi Terbit</p>
            <p class="mt-1 text-3xl font-extrabold">{{ $publishedPosts }}<span class="text-base font-semibold text-ink-500"> / {{ $totalPosts }} total</span></p>
        </div>
        <div class="card p-5">
            <p class="text-sm font-semibold text-ink-500">Pengaduan Baru</p>
            <p class="mt-1 text-3xl font-extrabold {{ $pendingComplaints > 0 ? 'text-amber-700' : '' }}">{{ $pendingComplaints }}</p>
            <a href="{{ route('admin.complaints.index', ['status' => 'menunggu']) }}" class="mt-1 inline-block text-xs font-semibold text-forest-700 underline underline-offset-2">Tindak lanjuti →</a>
        </div>
        <div class="card p-5">
            <p class="text-sm font-semibold text-ink-500">Pesan Belum Dibaca</p>
            <p class="mt-1 text-3xl font-extrabold {{ $unreadMessages > 0 ? 'text-red-700' : '' }}">{{ $unreadMessages }}</p>
        </div>
    </div>

    {{-- Kartu tindakan statistik --}}
    <div class="mt-6 grid gap-4 lg:grid-cols-2">
        <div class="card p-5">
            <h2 class="font-bold">Workflow Statistik</h2>
            <div class="mt-4 grid grid-cols-2 gap-3 text-sm">
                <a href="{{ route('admin.statistics.index', ['status' => 'submitted']) }}" class="rounded-xl border border-amber-300 bg-amber-50 p-4 hover:bg-amber-100">
                    <p class="text-2xl font-extrabold text-amber-700">{{ $pendingStatistics }}</p>
                    <p class="mt-1 font-semibold text-amber-800">Menunggu persetujuan</p>
                </a>
                <a href="{{ route('admin.statistics.index', ['status' => 'draft']) }}" class="rounded-xl border border-clay-200 bg-clay-50 p-4 hover:bg-clay-100">
                    <p class="text-2xl font-extrabold">{{ $draftStatistics }}</p>
                    <p class="mt-1 font-semibold text-ink-700">Draft</p>
                </a>
            </div>
            <a href="{{ route('admin.statistics.create') }}" class="btn-primary mt-4 w-full"><i data-lucide="plus" class="h-4 w-4"></i> Input Statistik Baru</a>
        </div>

        <div class="card p-5">
            <h2 class="font-bold">Statistik Terbaru</h2>
            <ul class="mt-3 divide-y divide-clay-200">
                @forelse ($recentStatistics as $stat)
                    <li class="flex items-center justify-between gap-3 py-2.5">
                        <div class="min-w-0">
                            <p class="truncate font-semibold">{{ $stat->unit?->name }}</p>
                            <p class="text-xs text-ink-500">{{ period_label($stat->period) }} · v{{ $stat->version }}</p>
                        </div>
                        @php($badge = ['approved' => 'badge-success', 'submitted' => 'badge-warning', 'rejected' => 'badge-danger', 'draft' => 'badge-neutral', 'withdrawn' => 'badge-info'][$stat->status->value])
                        <span class="{{ $badge }} shrink-0">{{ $stat->status->label() }}</span>
                    </li>
                @empty
                    <li class="py-3 text-sm text-ink-500">Belum ada statistik.</li>
                @endforelse
            </ul>
        </div>
    </div>

    <div class="mt-6 grid gap-4 lg:grid-cols-2">
        <div class="card p-5">
            <h2 class="font-bold">Aktivitas Terbaru</h2>
            <ul class="mt-3 space-y-3 text-sm">
                @forelse ($recentActivity as $activity)
                    <li class="flex gap-3">
                        <span class="mt-1 h-2 w-2 shrink-0 rounded-full bg-forest-500" aria-hidden="true"></span>
                        <div>
                            <p class="font-semibold">{{ $activity->description ?? $activity->action }}</p>
                            <p class="text-xs text-ink-500">{{ $activity->user?->name ?? 'Sistem' }} · {{ indonesian_date($activity->created_at, true) }}</p>
                        </div>
                    </li>
                @empty
                    <li class="text-ink-500">Belum ada aktivitas.</li>
                @endforelse
            </ul>
        </div>

        <div class="card p-5">
            <h2 class="font-bold">Pesan Masuk Terbaru</h2>
            <ul class="mt-3 divide-y divide-clay-200">
                @forelse ($recentMessages as $message)
                    <li class="flex items-center justify-between gap-3 py-2.5">
                        <a href="{{ route('admin.messages.show', $message) }}" class="min-w-0">
                            <p class="truncate font-semibold">{{ $message->name }} — {{ $message->subject ?? '(tanpa perihal)' }}</p>
                            <p class="text-xs text-ink-500">{{ indonesian_date($message->created_at, true) }}</p>
                        </a>
                        @if ($message->isUnread())
                            <span class="badge-danger shrink-0">Baru</span>
                        @endif
                    </li>
                @empty
                    <li class="py-3 text-sm text-ink-500">Belum ada pesan.</li>
                @endforelse
            </ul>
        </div>
    </div>
@endsection
