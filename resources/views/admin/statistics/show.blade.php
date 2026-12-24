@extends('layouts.admin')

@section('title', 'Detail Statistik')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Detail Statistik</h1>
            <p class="mt-1 text-sm text-ink-500">{{ $statistic->unit?->name }} — {{ period_label($statistic->period) }} · Versi {{ $statistic->version }}</p>
        </div>
        <a href="{{ route('admin.statistics.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        <div class="card p-6 lg:col-span-2">
            <h2 class="font-bold">Angka</h2>
            <dl class="mt-4 grid gap-4 sm:grid-cols-3">
                <div class="rounded-xl bg-clay-50 p-4">
                    <dt class="text-xs font-semibold text-ink-500">Omzet</dt>
                    <dd class="mt-1 text-lg font-extrabold text-forest-700">{{ rupiah($statistic->omzet) }}</dd>
                </div>
                <div class="rounded-xl bg-clay-50 p-4">
                    <dt class="text-xs font-semibold text-ink-500">Pendapatan</dt>
                    <dd class="mt-1 text-lg font-extrabold text-ocean-700">{{ rupiah($statistic->revenue) }}</dd>
                </div>
                <div class="rounded-xl bg-clay-50 p-4">
                    <dt class="text-xs font-semibold text-ink-500">Laba</dt>
                    <dd class="mt-1 text-lg font-extrabold">{{ rupiah($statistic->profit) }}</dd>
                </div>
            </dl>

            <dl class="mt-6 grid gap-3 text-sm sm:grid-cols-2">
                <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-ink-500">Jenis periode</dt>
                    <dd class="font-semibold">{{ $statistic->period_type->label() }}</dd>
                </div>
                <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-ink-500">Periode</dt>
                    <dd class="font-semibold">{{ $statistic->period }}</dd>
                </div>
                <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-ink-500">Status</dt>
                    <dd><span class="{{ ['approved' => 'badge-success', 'submitted' => 'badge-warning', 'rejected' => 'badge-danger', 'draft' => 'badge-neutral', 'withdrawn' => 'badge-info'][$statistic->status->value] }}">{{ $statistic->status->label() }}</span></dd>
                </div>
                <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-ink-500">Pengaju</dt>
                    <dd class="font-semibold">{{ $statistic->submittedBy?->name ?? '—' }}</dd>
                </div>
                <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-ink-500">Waktu ajukan</dt>
                    <dd class="font-semibold">{{ $statistic->submitted_at ? indonesian_date($statistic->submitted_at, true) : '—' }}</dd>
                </div>
                <div class="flex justify-between rounded-lg border border-clay-200 px-4 py-2.5">
                    <dt class="text-ink-500">Penyetuju</dt>
                    <dd class="font-semibold">{{ $statistic->approvedBy?->name ?? '—' }}</dd>
                </div>
            </dl>

            @if ($statistic->notes)
                <p class="mt-4 rounded-xl border border-clay-200 bg-clay-50 p-4 text-sm"><strong>Catatan:</strong> {{ $statistic->notes }}</p>
            @endif
        </div>

        <div class="card p-6">
            <h2 class="font-bold">Riwayat Persetujuan</h2>
            <ol class="mt-4 space-y-4">
                @forelse ($statistic->approvals as $approval)
                    <li class="relative border-l-2 border-clay-200 pl-4">
                        <span class="absolute -left-[7px] top-1.5 h-3 w-3 rounded-full {{ ['approved' => 'bg-forest-600', 'submitted' => 'bg-amber-500', 'rejected' => 'bg-red-600', 'updated' => 'bg-ocean-500', 'created' => 'bg-clay-300'][$approval->action] }}"></span>
                        <p class="text-sm font-semibold">{{ ucfirst($approval->action) }} @if ($approval->approver) oleh {{ $approval->approver->name }} @endif</p>
                        @if ($approval->reason)
                            <p class="mt-0.5 text-xs text-ink-500">{{ $approval->reason }}</p>
                        @endif
                        <p class="mt-0.5 text-xs text-ink-500">{{ indonesian_date($approval->created_at, true) }}</p>
                    </li>
                @empty
                    <li class="text-sm text-ink-500">Belum ada riwayat.</li>
                @endforelse
            </ol>

            @if ($statistic->status->value === 'submitted')
                @can('approve', $statistic)
                    <div class="mt-6 border-t border-clay-200 pt-4">
                        <form method="POST" action="{{ route('admin.statistics.approve', $statistic) }}" class="space-y-3">
                            @csrf
                            <label for="reason" class="label">Catatan persetujuan</label>
                            <input id="reason" name="reason" maxlength="500" class="input">
                            <button type="submit" class="btn-primary w-full"><i data-lucide="check" class="h-4 w-4"></i> Setujui</button>
                        </form>
                        <form method="POST" action="{{ route('admin.statistics.reject', $statistic) }}" class="mt-4 space-y-3">
                            @csrf
                            <label for="reason-reject" class="label">Alasan penolakan <span class="text-red-600">*</span></label>
                            <textarea id="reason-reject" name="reason" rows="2" required minlength="5" maxlength="500" class="textarea min-h-16"></textarea>
                            <button type="submit" class="btn-danger w-full"><i data-lucide="x" class="h-4 w-4"></i> Tolak</button>
                        </form>
                    </div>
                @else
                    <p class="mt-4 text-sm text-ink-500">Menunggu persetujuan Admin/Direktur.</p>
                @endcan
            @endif
        </div>
    </div>
@endsection
