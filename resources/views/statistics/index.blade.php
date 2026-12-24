@extends('layouts.app')

@section('title', 'Infografis')
@section('meta_description', 'Infografis perkembangan unit usaha: omzet, pendapatan, dan laba (data terverifikasi).')

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Infografis Perkembangan</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Statistik kinerja unit usaha. Seluruh angka di halaman ini telah melalui pemeriksaan dan <strong>disetujui Direktur/Admin</strong> sebelum dipublikasikan.</p>
        </div>
    </section>

    <div class="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        {{-- Filter --}}
        <form method="GET" action="{{ route('statistics.index') }}" class="card flex flex-col gap-3 p-4 sm:flex-row sm:items-end">
            <div class="sm:w-72">
                <label for="unit" class="label">Unit usaha</label>
                <select id="unit" name="unit" class="select" onchange="this.form.submit()">
                    <option value="">Semua unit</option>
                    @foreach ($units as $unit)
                        <option value="{{ $unit->id }}" @selected($selectedUnit === (int) $unit->id)>{{ $unit->name }}</option>
                    @endforeach
                </select>
            </div>
            <div class="sm:w-44">
                <label for="tahun" class="label">Tahun</label>
                <select id="tahun" name="tahun" class="select" onchange="this.form.submit()">
                    @forelse ($years as $year)
                        <option value="{{ $year }}" @selected($selectedYear === (int) $year)>{{ $year }}</option>
                    @empty
                        <option value="{{ now()->year }}" @selected>{{ now()->year }}</option>
                    @endforelse
                </select>
            </div>
            <noscript><button type="submit" class="btn-primary">Terapkan</button></noscript>
        </form>

        @unless ($hasData)
            <div class="todo-placeholder mt-8">
                Belum ada statistik yang disetujui untuk ditampilkan. Statistik akan muncul di halaman ini <strong>setelah</strong> Direktur/Admin menyetujuinya di panel admin (workflow: draft → ajukan → setujui).
            </div>
        @endunless

        @if ($hasData)
            {{-- Ringkasan tahunan --}}
            <section class="mt-8 grid gap-4 sm:grid-cols-3" aria-label="Ringkasan {{ $summary['year'] }}">
                <div class="card p-6">
                    <p class="text-sm font-semibold text-ink-500 dark:text-slate-400">Total Omzet {{ $summary['year'] }}</p>
                    <p class="mt-2 text-2xl font-extrabold text-forest-700">{{ rupiah($summary['omzet']) }}</p>
                </div>
                <div class="card p-6">
                    <p class="text-sm font-semibold text-ink-500 dark:text-slate-400">Total Pendapatan {{ $summary['year'] }}</p>
                    <p class="mt-2 text-2xl font-extrabold text-ocean-700">{{ rupiah($summary['revenue']) }}</p>
                </div>
                <div class="card p-6">
                    <p class="text-sm font-semibold text-ink-500 dark:text-slate-400">Total Laba {{ $summary['year'] }}</p>
                    <p class="mt-2 text-2xl font-extrabold text-ink-900 dark:text-slate-100">{{ rupiah($summary['profit']) }}</p>
                </div>
            </section>

            {{-- Grafik bulanan --}}
            <section class="card mt-8 p-6" aria-labelledby="judul-grafik-bulanan">
                <h2 id="judul-grafik-bulanan" class="font-bold text-lg">Tren Bulanan {{ $selectedYear }}</h2>
                <p class="text-sm text-ink-500 dark:text-slate-400">Perbandingan omzet, pendapatan, dan laba per bulan (data terverifikasi).</p>
                <div class="mt-6 h-80"><canvas id="chart-monthly" role="img" aria-label="Grafik tren bulanan omzet, pendapatan, dan laba"></canvas></div>
            </section>

            {{-- Grafik per unit --}}
            @if ($unitComparison->isNotEmpty())
                <section class="card mt-8 p-6" aria-labelledby="judul-grafik-unit">
                    <h2 id="judul-grafik-unit" class="font-bold text-lg">Kontribusi per Unit Usaha {{ $selectedYear }}</h2>
                    <div class="mt-6 h-72"><canvas id="chart-units" role="img" aria-label="Grafik kontribusi omzet per unit usaha"></canvas></div>
                </section>
            @endif

            <p class="mt-6 text-xs text-ink-500 dark:text-slate-400">Catatan: angka mungkin belum mencakup seluruh bulan tahun berjalan — hanya periode yang telah disetujui.</p>
        @endif

        {{-- Laporan Keuangan animasi (data dari panel admin) --}}
        @include('statistics._finance')
    </div>

    @push('scripts')
        @if ($hasData)
            <script>
                (function () {
                    const monthly = @json($monthly);
                    const labels = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];

                    const money = (ctx) => window.formatRupiah(ctx.parsed.y ?? ctx.parsed);

                    new Chart(document.getElementById('chart-monthly'), {
                        type: 'line',
                        data: {
                            labels,
                            datasets: [
                                { label: 'Omzet', data: monthly.series.omzet, borderColor: '#15803d', backgroundColor: 'rgba(21,128,61,0.12)', fill: true, tension: 0.35, borderWidth: 2 },
                                { label: 'Pendapatan', data: monthly.series.revenue, borderColor: '#0284c7', backgroundColor: 'rgba(2,132,199,0.10)', fill: true, tension: 0.35, borderWidth: 2 },
                                { label: 'Laba', data: monthly.series.profit, borderColor: '#b45309', borderDash: [6, 4], fill: false, tension: 0.35, borderWidth: 2 },
                            ],
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            interaction: { mode: 'index', intersect: false },
                            scales: {
                                y: { ticks: { callback: (v) => 'Rp ' + new Intl.NumberFormat('id-ID', { notation: 'compact' }).format(v) } },
                            },
                            plugins: {
                                tooltip: { callbacks: { label: (ctx) => ctx.dataset.label + ': ' + window.formatRupiah(ctx.parsed.y) } },
                            },
                        },
                    });

                    const unitData = @json($unitComparison);
                    const unitCanvas = document.getElementById('chart-units');
                    if (unitCanvas && unitData.length) {
                        new Chart(unitCanvas, {
                            type: 'bar',
                            data: {
                                labels: unitData.map((d) => d.unit),
                                datasets: [
                                    { label: 'Omzet', data: unitData.map((d) => d.omzet), backgroundColor: '#15803d', borderRadius: 6 },
                                    { label: 'Pendapatan', data: unitData.map((d) => d.revenue), backgroundColor: '#0284c7', borderRadius: 6 },
                                    { label: 'Laba', data: unitData.map((d) => d.profit), backgroundColor: '#86efac', borderRadius: 6 },
                                ],
                            },
                            options: {
                                responsive: true,
                                maintainAspectRatio: false,
                                scales: { y: { ticks: { callback: (v) => 'Rp ' + new Intl.NumberFormat('id-ID', { notation: 'compact' }).format(v) } } },
                                plugins: {
                                    tooltip: { callbacks: { label: (ctx) => ctx.dataset.label + ': ' + window.formatRupiah(ctx.parsed.y) } },
                                },
                            },
                        });
                    }
                })();
            </script>
        @endif
    @endpush
@endsection
