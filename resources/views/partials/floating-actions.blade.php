@php($wa = wa_number(setting('contact_whatsapp')))
@php($googleForm = setting('complaint_google_form_url'))

{{-- Tombol mengambang: Bot Aduan + WhatsApp resmi + Kembali ke Atas --}}
<div class="fixed bottom-5 right-5 z-40 flex flex-col items-end gap-3" x-data="{ botOpen: false }">
    {{-- Kartu Bot Aduan sederhana --}}
    <div x-show="botOpen" x-cloak x-transition.opacity.duration.200ms
         class="w-72 overflow-hidden rounded-2xl border border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 shadow-2xl dark:border-slate-700 dark:bg-slate-800"
         role="dialog" aria-label="Bot Aduan BUMDes">
        <div class="flex items-center gap-2.5 bg-forest-700 px-4 py-3 text-white">
            <i data-lucide="bot" class="h-5 w-5" aria-hidden="true"></i>
            <div class="text-sm font-bold">Bot Aduan BUMDes</div>
            <button type="button" class="ml-auto rounded p-1 hover:bg-white/10" @click="botOpen = false" aria-label="Tutup bot">
                <i data-lucide="x" class="h-4 w-4" aria-hidden="true"></i>
            </button>
        </div>
        <div class="space-y-2.5 p-4">
            <p class="rounded-xl bg-clay-100 dark:bg-slate-800 px-3 py-2 text-xs text-ink-700 dark:bg-slate-700 dark:text-slate-200">
                Halo! Saya bot aduan. Pilih topik aduan Anda — formulir akan terbuka dan aduan Anda langsung kami terima.
            </p>
            @if ($googleForm)
                @foreach (['Layanan Unit Usaha' => 'store', 'Infrastruktur Desa' => 'road', 'Saran & Aspirasi' => 'lightbulb', 'Lainnya' => 'more-horizontal'] as $topic => $icon)
                    <a href="{{ $googleForm }}" target="_blank" rel="noopener noreferrer"
                       class="flex items-center gap-2.5 rounded-xl border border-clay-200 dark:border-slate-700 px-3 py-2.5 text-sm font-semibold text-ink-700 dark:text-slate-200 transition-all hover:-translate-y-0.5 hover:border-forest-300 hover:bg-forest-50 hover:text-forest-800 dark:border-slate-600 dark:text-slate-200 dark:hover:bg-slate-700"
                       @click="botOpen = false">
                        <i data-lucide="{{ $icon }}" class="h-4 w-4 text-forest-700 dark:text-emerald-400" aria-hidden="true"></i>
                        {{ $topic }}
                    </a>
                @endforeach
            @else
                <p class="rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                    Tautan form aduan belum dipasang — <strong>TODO: KONFIRMASI BUMDes</strong> (isi "Tautan Google Form aduan" di Pengaturan).
                </p>
            @endif
            @if ($wa)
                <p class="pt-1 text-center text-xs text-ink-500 dark:text-slate-400">atau hubungi langsung</p>
                <a href="https://wa.me/{{ $wa }}" target="_blank" rel="noopener noreferrer"
                   class="flex items-center justify-center gap-2 rounded-xl bg-forest-600 px-3 py-2.5 text-sm font-bold text-white hover:bg-forest-700">
                    <i data-lucide="message-circle" class="h-4 w-4" aria-hidden="true"></i> Chat CS via WhatsApp
                </a>
            @endif
        </div>
    </div>

    {{-- Tombol Bot Aduan --}}
    <button type="button" @click="botOpen = !botOpen"
            class="flex h-11 w-11 items-center justify-center rounded-full bg-gradient-to-br from-emerald-500 to-sky-600 text-white shadow-lg transition-transform hover:scale-105"
            aria-haspopup="dialog" :aria-expanded="botOpen" aria-label="Buka bot aduan">
        <i data-lucide="bot" class="h-5 w-5" aria-hidden="true"></i>
    </button>

    @if ($wa)
        <a href="https://wa.me/{{ $wa }}?text={{ rawurlencode('Halo, saya ingin bertanya tentang layanan '.setting('site_name', 'BUMDes')) }}"
           target="_blank" rel="noopener noreferrer"
           class="flex h-11 w-11 items-center justify-center rounded-full bg-forest-600 text-white shadow-lg transition-transform hover:scale-105"
           aria-label="Hubungi via WhatsApp">
            <i data-lucide="message-circle" class="h-5 w-5" aria-hidden="true"></i>
        </a>
    @endif

    <button type="button"
            x-data="{ show: window.scrollY > 300 }"
            @scroll.window="show = window.scrollY > 300"
            x-show="show"
            x-transition:enter="transition duration-300 ease-out"
            x-transition:enter-start="opacity-0 translate-y-3"
            x-transition:enter-end="opacity-100 translate-y-0"
            x-transition:leave="transition duration-200 ease-in"
            x-transition:leave-end="opacity-0 translate-y-3"
            x-cloak
            @click="window.scrollTo({ top: 0, behavior: 'smooth' })"
            class="flex h-11 w-11 items-center justify-center rounded-full bg-ink-900/80 text-white shadow-lg backdrop-blur transition-colors hover:bg-ink-900"
            aria-label="Kembali ke atas">
        <i data-lucide="arrow-up" class="h-5 w-5" aria-hidden="true"></i>
    </button>
</div>

<style>[x-cloak]{display:none!important}</style>
