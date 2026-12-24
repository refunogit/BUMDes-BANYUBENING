{{--
    Banner tema hari besar otomatis (Tahun Baru / Idul Fitri / Hari Kemerdekaan).
    Hanya muncul bila tema aktif (kalender otomatis + sakelar ON). Pada 00:00 WIB
    hari setelah rentang berakhir, banner & ornamen tercabut sendiri.
--}}
@if (($season['theme'] ?? null) && ! ($season['blocked'] ?? false))
    @php($theme = $season['theme'])
    @php($accent = match ($theme) {
        'new_year' => 'from-sky-500 via-indigo-500 to-purple-600',
        'independence' => 'from-red-600 via-red-500 to-white',
        default => 'from-emerald-600 via-teal-500 to-amber-400', // eid
    })
    @php($icon = match ($theme) {
        'new_year' => 'sparkles',
        'independence' => 'flag',
        default => 'moon-star',
    })

    <div class="seasonal-banner relative overflow-hidden bg-gradient-to-r {{ $accent }} text-white shadow-md" role="note" aria-label="{{ $season['label'] }}">
        {{-- Ornamen pinggir SVG ringan --}}
        <svg class="pointer-events-none absolute -left-4 top-0 h-full w-24 opacity-25" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            @if ($theme === 'independence')
                <path d="M0 0 L100 100 M0 25 L75 100 M0 50 L50 100 M0 75 L25 100" stroke="currentColor" stroke-width="6" fill="none"/>
            @elseif ($theme === 'eid')
                <circle cx="18" cy="20" r="9" fill="currentColor"/><circle cx="45" cy="35" r="5" fill="currentColor"/><path d="M12 70 q8 -10 16 0 q8 10 16 0" stroke="currentColor" stroke-width="3" fill="none"/>
            @else
                <path d="M10 10 L22 10 M16 4 L16 16 M40 30 L52 30 M46 24 L46 36 M25 60 L37 60 M31 54 L31 66" stroke="currentColor" stroke-width="4" fill="none"/><circle cx="70" cy="80" r="6" fill="currentColor"/>
            @endif
        </svg>
        <svg class="pointer-events-none absolute -right-4 top-0 h-full w-24 rotate-180 opacity-25" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            @if ($theme === 'independence')
                <path d="M0 0 L100 100 M0 25 L75 100 M0 50 L50 100 M0 75 L25 100" stroke="currentColor" stroke-width="6" fill="none"/>
            @elseif ($theme === 'eid')
                <circle cx="18" cy="20" r="9" fill="currentColor"/><circle cx="45" cy="35" r="5" fill="currentColor"/><path d="M12 70 q8 -10 16 0 q8 10 16 0" stroke="currentColor" stroke-width="3" fill="none"/>
            @else
                <path d="M10 10 L22 10 M16 4 L16 16 M40 30 L52 30 M46 24 L46 36 M25 60 L37 60 M31 54 L31 66" stroke="currentColor" stroke-width="4" fill="none"/><circle cx="70" cy="80" r="6" fill="currentColor"/>
            @endif
        </svg>

        <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-center gap-2 px-4 py-2.5 text-center text-sm font-semibold sm:px-6">
            <i data-lucide="{{ $icon }}" class="h-4 w-4" aria-hidden="true"></i>
            <span>{{ $season['greeting'] }}</span>
            @if ($season['ends_at'])
                <span class="rounded-full bg-white/20 px-2 py-0.5 text-xs">sampai {{ indonesian_date($season['ends_at']) }} · otomatis kembali normal</span>
            @endif
        </div>
    </div>
@endif
