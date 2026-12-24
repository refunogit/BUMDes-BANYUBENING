@extends('layouts.admin')

@section('title', 'Statistik')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Statistik Unit Usaha</h1>
            <p class="mt-1 text-sm text-ink-500">Workflow: <span class="badge-neutral">Draft</span> → <span class="badge-warning">Menunggu</span> → <span class="badge-success">Disetujui</span>. Hanya "Disetujui" tampil di website.</p>
        </div>
        <a href="{{ route('admin.statistics.create') }}" class="btn-primary"><i data-lucide="plus" class="h-4 w-4"></i> Input Statistik</a>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <select name="status" class="select sm:w-52">
            <option value="">Semua status</option>
            @foreach ($statuses as $status)
                <option value="{{ $status->value }}" @selected(request('status') === $status->value)>{{ $status->label() }}</option>
            @endforeach
        </select>
        <select name="unit" class="select sm:w-56">
            <option value="">Semua unit</option>
            @foreach ($units as $unit)
                <option value="{{ $unit->id }}" @selected(request('unit') == $unit->id)>{{ $unit->name }}</option>
            @endforeach
        </select>
        <select name="period_type" class="select sm:w-44">
            <option value="">Semua periode</option>
            <option value="monthly" @selected(request('period_type') === 'monthly')>Bulanan</option>
            <option value="yearly" @selected(request('period_type') === 'yearly')>Tahunan</option>
        </select>
        <button type="submit" class="btn-outline shrink-0">Filter</button>
    </form>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Unit</th>
                    <th class="px-4 py-3">Periode</th>
                    <th class="px-4 py-3">Omzet</th>
                    <th class="px-4 py-3">Pendapatan</th>
                    <th class="px-4 py-3">Laba</th>
                    <th class="px-4 py-3">Status</th>
                    <th class="px-4 py-3">Pengaju</th>
                    <th class="px-4 py-3 text-right">Aksi</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($statistics as $stat)
                    <tr class="hover:bg-clay-50">
                        <td class="px-4 py-3 font-semibold">{{ $stat->unit?->name }}</td>
                        <td class="px-4 py-3">{{ period_label($stat->period) }} <span class="text-xs text-ink-500">({{ $stat->period_type === \App\Enums\StatisticPeriod::Monthly->value ? 'bulanan' : 'tahunan' }} · v{{ $stat->version }})</span></td>
                        <td class="px-4 py-3">{{ rupiah($stat->omzet) }}</td>
                        <td class="px-4 py-3">{{ rupiah($stat->revenue) }}</td>
                        <td class="px-4 py-3">{{ rupiah($stat->profit) }}</td>
                        <td class="px-4 py-3">
                            <span class="{{ ['approved' => 'badge-success', 'submitted' => 'badge-warning', 'rejected' => 'badge-danger', 'draft' => 'badge-neutral', 'withdrawn' => 'badge-info'][$stat->status->value] }}">{{ $stat->status->label() }}</span>
                        </td>
                        <td class="px-4 py-3 text-xs">{{ $stat->submittedBy?->name ?? '—' }}</td>
                        <td class="px-4 py-3">
                            <div class="flex justify-end gap-2">
                                <a href="{{ route('admin.statistics.show', $stat) }}" class="btn-ghost btn-sm" title="Detail & riwayat"><i data-lucide="history" class="h-4 w-4"></i></a>
                                <a href="{{ route('admin.statistics.edit', $stat) }}" class="btn-ghost btn-sm" title="Edit"><i data-lucide="pencil" class="h-4 w-4"></i></a>
                                @if ($stat->status->value === 'draft' || $stat->status->value === 'rejected')
                                    <form method="POST" action="{{ route('admin.statistics.submit', $stat) }}">
                                        @csrf
                                        <button type="submit" class="btn-outline btn-sm" title="Ajukan persetujuan">Ajukan</button>
                                    </form>
                                @endif
                                @if ($stat->status->value === 'submitted')
                                    @can('approve', $stat)
                                        <button type="button" class="btn-outline btn-sm" onclick="document.getElementById('approve-{{ $stat->id }}').showModal()">Setujui / Tolak</button>
                                    @endcan
                                @endif
                                <form method="POST" action="{{ route('admin.statistics.destroy', $stat) }}" onsubmit="return confirm('Hapus statistik ini?')">
                                    @csrf @method('DELETE')
                                    <button type="submit" class="btn-ghost btn-sm text-red-700" title="Hapus"><i data-lucide="trash-2" class="h-4 w-4"></i></button>
                                </form>
                            </div>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="8" class="px-4 py-8 text-center text-ink-500">Belum ada statistik.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $statistics->links() }}</div>

    @foreach ($statistics->where('status.value', 'submitted') as $stat)
        @can('approve', $stat)
            {{-- Modal approve/reject --}}
            <dialog id="approve-{{ $stat->id }}" class="w-[28rem] rounded-2xl p-0 backdrop:bg-black/50">
                <div class="p-6">
                    <h2 class="font-bold text-lg">Persetujuan Statistik</h2>
                    <p class="mt-1 text-sm text-ink-500">{{ $stat->unit?->name }} — {{ period_label($stat->period) }} (v{{ $stat->version }})</p>
                    <dl class="mt-4 space-y-1 rounded-xl bg-clay-50 p-4 text-sm">
                        <div class="flex justify-between"><dt class="text-ink-500">Omzet</dt><dd class="font-semibold">{{ rupiah($stat->omzet) }}</dd></div>
                        <div class="flex justify-between"><dt class="text-ink-500">Pendapatan</dt><dd class="font-semibold">{{ rupiah($stat->revenue) }}</dd></div>
                        <div class="flex justify-between"><dt class="text-ink-500">Laba</dt><dd class="font-semibold">{{ rupiah($stat->profit) }}</dd></div>
                    </dl>

                    <form method="POST" action="{{ route('admin.statistics.approve', $stat) }}" class="mt-4">
                        @csrf
                        <label for="reason-approve-{{ $stat->id }}" class="label">Catatan (opsional)</label>
                        <input id="reason-approve-{{ $stat->id }}" name="reason" maxlength="500" class="input">
                        <button type="submit" class="btn-primary mt-3 w-full"><i data-lucide="check" class="h-4 w-4"></i> Setujui &amp; Publikasikan</button>
                    </form>

                    <form method="POST" action="{{ route('admin.statistics.reject', $stat) }}" class="mt-3 border-t border-clay-200 pt-4">
                        @csrf
                        <label for="reason-reject-{{ $stat->id }}" class="label">Alasan penolakan <span class="text-red-600">*</span></label>
                        <textarea id="reason-reject-{{ $stat->id }}" name="reason" rows="2" required minlength="5" maxlength="500" class="textarea min-h-16"></textarea>
                        <button type="submit" class="btn-danger mt-3 w-full"><i data-lucide="x" class="h-4 w-4"></i> Tolak</button>
                    </form>

                    <button type="button" class="btn-ghost mt-3 w-full" onclick="document.getElementById('approve-{{ $stat->id }}').close()">Batal</button>
                </div>
            </dialog>
        @endcan
    @endforeach
@endsection
