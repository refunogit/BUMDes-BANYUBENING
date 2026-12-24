@php($wa = wa_number(setting('contact_whatsapp')))

{{-- Tombol mengambang: WhatsApp resmi + Kembali ke Atas --}}
<div class="fixed bottom-5 right-5 z-40 flex flex-col items-end gap-3">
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
