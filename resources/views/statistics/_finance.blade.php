{{--
    Seksi Laporan Keuangan animasi di halaman publik /infografis.
    Data dari Super Admin (panel → Laporan Keuangan). TANPA tombol unduh:
    unduhan/etak hanya tersedia untuk Super Admin di panel.
    Animasi: counter angka & bar (laba rugi/arus kas/perubahan modal) yang
    bergerak saat bagian masuk viewport, donut neraca via Chart.js.
--}}
@if ($financePeriod && $financeRows->isNotEmpty())
    @php($finance = collect([
        'laba_rugi' => $financeRows->get('laba_rugi', collect()),
        'arus_kas' => $financeRows->get('arus_kas', collect()),
        'neraca' => $financeRows->get('neraca', collect()),
        'perubahan_modal' => $financeRows->get('perubahan_modal', collect()),
    ]))
    @php($totalOf = fn ($rows, $group = null) => $rows->when($group !== null, fn ($c) => $c->where('item_group', $group))->where('is_total', true)->sum('amount'))
    @php($rowOf = fn ($rows, $contains) => $rows->first(fn ($r) => str_contains(strtolower($r->label), $contains)))

    <section class="mt-10" x-data="financeAnim" x-intersect.once.margin.-100px="shown = true" aria-labelledby="judul-finance">
        <div class="flex flex-wrap items-end justify-between gap-3">
            <div>
                <h2 id="judul-finance" class="section-title section-accent">Laporan Keuangan — Animasi Interaktif</h2>
                <p class="mt-1 text-sm text-ink-500 dark:text-slate-400">Periode <strong>{{ implode('/', array_reverse(explode('-', $financePeriod))) }}</strong> · gerakkan/scroll halaman, angka & grafik menyala sendiri.</p>
            </div>
            <div class="flex flex-wrap items-center gap-3">
                {{-- Tombol unduh hanya muncul bila Super Admin mengaktifkan sakelar di Pengaturan (OFF = seakan tidak pernah ada) --}}
                @if (setting('infographic_download_enabled') === '1')
                    <a href="{{ route('infographic.download', ['period' => $financePeriod]) }}"
                       class="btn btn-primary btn-sm" target="_blank" rel="noopener">
                        <i data-lucide="file-down" class="h-4 w-4" aria-hidden="true"></i> Unduh Infografis (PDF)
                    </a>
                @endif
                <span class="badge badge-info">Data resmi dari pengurus</span>
            </div>
        </div>

        {{-- 1) LABA RUGI: bar beban + laba bersih counter --}}
        @php($lr = $finance['laba_rugi'])
        @if ($lr->isNotEmpty())
            @php($lrMax = $lr->where('is_total', false)->whereNotNull('amount')->max(fn ($r) => abs($r->amount)) ?: 1)
            <div class="card mt-6 p-6">
                <h3 class="font-heading text-lg font-bold">1 · Laporan Laba Rugi</h3>
                <p class="text-xs text-ink-500 dark:text-slate-400">Pendapatan dan belana selama periode.</p>
                <div class="mt-5 space-y-3">
                    @foreach ($lr as $row)
                        <div>
                            <div class="flex items-center justify-between text-sm">
                                <span class="font-semibold {{ $row->is_total ? 'text-forest-800 dark:text-emerald-300' : '' }}">{{ $row->label }}</span>
                                <span class="font-mono tabular-nums {{ $row->is_total ? 'font-bold text-forest-800 dark:text-emerald-300' : 'text-ink-500 dark:text-slate-400' }}">
                                    {{ $row->amount === null ? '—' : 'Rp ' . number_format($row->amount, 0, ',', '.') }}
                                </span>
                            </div>
                            @if ($row->amount !== null)
                                <div class="mt-1 h-2.5 overflow-hidden rounded-full bg-clay-100 dark:bg-slate-800">
                                    <div data-bar="{{ round(abs($row->amount) / $lrMax * 100) }}"
                                         class="h-full rounded-full {{ $row->is_total ? 'bg-gradient-to-r from-emerald-500 to-emerald-600' : 'bg-gradient-to-r from-sky-400 to-sky-600' }}"
                                         role="presentation"></div>
                                </div>
                            @endif
                        </div>
                    @endforeach
                </div>
            </div>
        @endif

        {{-- 2) ARUS KAS: dua kolom masuk/keluar + saldo akhir --}}
        @php($ak = $finance['arus_kas'])
        @if ($ak->isNotEmpty())
            @php($akMax = $ak->where('is_total', false)->whereNotNull('amount')->max(fn ($r) => abs($r->amount)) ?: 1)
            <div class="card mt-6 p-6">
                <h3 class="font-heading text-lg font-bold">2 · Laporan Arus Kas</h3>
                <p class="text-xs text-ink-500 dark:text-slate-400">Uang yang masuk dan keluar selama periode.</p>
                <div class="mt-5 grid gap-8 md:grid-cols-2">
                    <div>
                        <p class="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-emerald-400">Arus Kas Masuk</p>
                        <div class="mt-3 space-y-3">
                            @foreach ($ak->where('item_group', 'kas_masuk') as $row)
                                @if ($row->amount !== null)
                                    <div>
                                        <div class="flex justify-between text-sm"><span class="font-semibold {{ $row->is_total ? 'text-forest-700 dark:text-emerald-300' : '' }}">{{ $row->label }}</span><span class="font-mono tabular-nums text-ink-500 dark:text-slate-400">Rp {{ number_format($row->amount, 0, ',', '.') }}</span></div>
                                        <div class="mt-1 h-2.5 overflow-hidden rounded-full bg-clay-100 dark:bg-slate-800"><div data-bar="{{ round(abs($row->amount) / $akMax * 100) }}" class="h-full rounded-full bg-forest-500"></div></div>
                                    </div>
                                @endif
                            @endforeach
                        </div>
                    </div>
                    <div>
                        <p class="text-xs font-bold uppercase tracking-wider text-red-700">Arus Kas Keluar</p>
                        <div class="mt-3 space-y-3">
                            @foreach ($ak->where('item_group', 'kas_keluar') as $row)
                                @if ($row->amount !== null)
                                    <div>
                                        <div class="flex justify-between text-sm"><span class="font-semibold {{ $row->is_total ? 'text-red-700' : '' }}">{{ $row->label }}</span><span class="font-mono tabular-nums text-ink-500 dark:text-slate-400">Rp {{ number_format($row->amount, 0, ',', '.') }}</span></div>
                                        <div class="mt-1 h-2.5 overflow-hidden rounded-full bg-clay-100 dark:bg-slate-800"><div data-bar="{{ round(abs($row->amount) / $akMax * 100) }}" class="h-full rounded-full bg-red-400"></div></div>
                                    </div>
                                @endif
                            @endforeach
                        </div>
                    </div>
                </div>
                {{-- Ringkasan bawah --}}
                <div class="mt-6 flex flex-wrap gap-3">
                    @foreach ($ak->where('item_group') === false ? [] : $ak->whereIn('item_group', ['ringkasan', '']) as $row)
                        <div class="rounded-xl border border-clay-200 bg-clay-50 px-4 py-2 text-sm dark:border-slate-700 dark:bg-slate-800">
                            <span class="font-semibold {{ $row->is_total ? 'text-forest-800 dark:text-emerald-300' : '' }}">{{ $row->label }}:</span>
                            <span class="font-mono font-bold">Rp {{ number_format($row->amount ?? 0, 0, ',', '.') }}</span>
                        </div>
                    @endforeach
                </div>
            </div>
        @endif

        {{-- 3) NERACA: donut aset + kolom kewajiban/ekuitas --}}
        @php($nr = $finance['neraca'])
        @if ($nr->isNotEmpty())
            @php($aset = $nr->where('item_group', 'aset')->where('is_total', false)->whereNotNull('amount'))
            <div class="card mt-6 p-6">
                <h3 class="font-heading text-lg font-bold">3 · Neraca (Posisi Keuangan)</h3>
                <p class="text-xs text-ink-500 dark:text-slate-400">Milik usaha (aset) dibanding utang dan modal.</p>
                <div class="mt-5 grid items-center gap-8 md:grid-cols-2">
                    <div class="mx-auto h-64 w-full max-w-xs"><canvas id="chart-neraca" role="img" aria-label="Komposisi aset"></canvas></div>
                    <div class="space-y-6">
                        @foreach (['aset' => 'Aset (Aktiva)', 'kewajiban' => 'Kewajiban (Utang)', 'ekuitas' => 'Ekuitas (Modal)'] as $grp => $grpLabel)
                            <div>
                                <p class="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-emerald-400">{{ $grpLabel }}</p>
                                <ul class="mt-2 space-y-1.5">
                                    @foreach ($nr->where('item_group', $grp) as $row)
                                        <li class="flex justify-between text-sm">
                                            <span class="{{ $row->is_total ? 'font-bold text-forest-800 dark:text-emerald-300' : 'text-ink-700 dark:text-slate-200' }}">{{ $row->label }}</span>
                                            <span class="font-mono tabular-nums {{ $row->is_total ? 'font-bold text-forest-800 dark:text-emerald-300' : 'text-ink-500 dark:text-slate-400' }}">Rp {{ number_format($row->amount ?? 0, 0, ',', '.') }}</span>
                                        </li>
                                    @endforeach
                                </ul>
                            </div>
                        @endforeach
                        @php($rumusAset = $totalOf($nr, 'aset'); $rumusKew = $totalOf($nr, 'kewajiban'); $rumusEku = $totalOf($nr, 'ekuitas'))
                        @if ($rumusAset)
                            <p class="rounded-xl border border-forest-200 bg-forest-50 px-4 py-2.5 text-center text-sm font-bold text-forest-800 dark:bg-slate-800 dark:border-slate-600 dark:text-emerald-300">
                                Rumus: Aset Rp {{ number_format($rumusAset, 0, ',', '.') }} = Kewajiban Rp {{ number_format($rumusKew, 0, ',', '.') }} + Ekuitas Rp {{ number_format($rumusEku, 0, ',', '.') }}
                            </p>
                        @endif
                    </div>
                </div>
            </div>
        @endif

        {{-- 4) PERUBAHAN MODAL: bar berurutan awal → akhir --}}
        @php($pm = $finance['perubahan_modal'])
        @if ($pm->isNotEmpty())
            @php($pmMax = $pm->whereNotNull('amount')->max(fn ($r) => abs($r->amount)) ?: 1)
            <div class="card mt-6 p-6">
                <h3 class="font-heading text-lg font-bold">4 · Laporan Perubahan Modal</h3>
                <p class="text-xs text-ink-500 dark:text-slate-400">Perubahan modal selama periode.</p>
                <div class="mt-5 space-y-3">
                    @foreach ($pm as $row)
                        @if ($row->amount !== null)
                            <div>
                                <div class="flex justify-between text-sm"><span class="font-semibold {{ $row->is_total ? 'text-forest-800 dark:text-emerald-300' : '' }}">{{ $row->label }}</span><span class="font-mono tabular-nums {{ ($row->amount ?? 0) < 0 ? 'text-red-600' : '' }}">Rp {{ number_format($row->amount, 0, ',', '.') }}</span></div>
                                <div class="mt-1 h-2.5 overflow-hidden rounded-full bg-clay-100 dark:bg-slate-800"><div data-bar="{{ round(abs($row->amount) / $pmMax * 100) }}" class="h-full rounded-full {{ ($row->amount ?? 0) < 0 ? 'bg-red-400' : 'bg-gradient-to-r from-emerald-500 to-teal-600' }}"></div></div>
                            </div>
                        @endif
                    @endforeach
                </div>
            </div>
        @endif

        {{-- 5) CATATAN --}}
        @if ($financeNotes->isNotEmpty())
            <div class="card mt-6 p-6">
                <h3 class="font-heading text-lg font-bold">5 · Catatan atas Laporan Keuangan</h3>
                <div class="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                    @foreach ($financeNotes as $note)
                        <div class="rounded-xl border border-clay-200 p-4 transition-all duration-300 hover:-translate-y-1 hover:shadow-md dark:border-slate-700">
                            <p class="flex items-center gap-2 font-bold text-forest-800 dark:text-emerald-300"><i data-lucide="book-open" class="h-4 w-4" aria-hidden="true"></i> {{ $note->title }}</p>
                            <p class="mt-2 text-sm leading-relaxed text-ink-500 dark:text-slate-400">{{ $note->description }}</p>
                        </div>
                    @endforeach
                </div>
            </div>
        @endif

        {{-- Donut neraca (Chart.js animasi saat scroll masuk) --}}
        @if (isset($aset) && $aset->isNotEmpty())
            @once
                <script>
                    document.addEventListener('DOMContentLoaded', () => {
                        const canvas = document.getElementById('chart-neraca');
                        if (!canvas || !window.Chart) return;
                        const data = {{ $aset->values()->map(fn ($r) => ['label' => $r->label, 'amount' => (int) $r->amount])->toJson() }};
                        const observer = new IntersectionObserver((entries) => {
                            if (!entries.some((e) => e.isIntersecting)) return;
                            observer.disconnect();
                            const palette = ['#047857', '#0ea5e9', '#d97706', '#6366f1', '#14b8a6', '#f43f5e'];
                            new Chart(canvas, {
                                type: 'doughnut',
                                data: {
                                    labels: data.map((d) => d.label),
                                    datasets: [{ data: data.map((d) => d.amount), backgroundColor: palette, borderWidth: 2, borderColor: '#ffffff' }],
                                },
                                options: {
                                    responsive: true,
                                    maintainAspectRatio: false,
                                    animation: { duration: 1200, easing: 'easeOutCubic' },
                                    plugins: {
                                        legend: { position: 'bottom' },
                                        tooltip: { callbacks: { label: (c) => ' ' + c.label + ': ' + window.formatRupiah(c.parsed) } },
                                    },
                                },
                            });
                        }, { threshold: 0.4 });
                        observer.observe(canvas);
                    });
                </script>
            @endonce
        @endif
    </section>
@endif
