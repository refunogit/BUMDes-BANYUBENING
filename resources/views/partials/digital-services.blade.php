{{--
    KATALOG LAYANAN PEMBAYARAN DI LOKET BUMDes (v3.3.2, mengikuti desain pemilik).
    Sifat INFORMASI — BUKAN transaksi online: warga datang ke loket atau bertanya
    via WhatsApp petugas (nomor diisi Super Admin di Pengaturan).
    Fitur: kotak pencarian realtime, chip filter kategori, tanda "Populer",
    status "Tersedia di Loket", tombol "Tanya via WhatsApp" per layanan,
    dan panduan "Cara Mudah Bertransaksi di Loket BUMDes" (3 langkah).
    Data: $digitalServices (App\Models\DigitalService; active + available + ordered).
    $compact: opsional — true saat dipakai di halaman /layanan (padding lebih kecil).
    Kartu dirender server-side (SEO + fallback tanpa JS); filter/pencarian via Alpine.
--}}
@php($compact = $compact ?? false)
@php($wa = wa_number(setting('contact_whatsapp')))
<section class="{{ $compact ? 'py-10' : 'py-16' }} bg-slate-50 dark:bg-slate-950"
         aria-labelledby="judul-layanan-digital">
    <div class="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        <div class="rounded-3xl border border-clay-200 bg-white p-6 shadow-sm sm:p-10 dark:border-slate-700 dark:bg-slate-900">

            {{-- Kepala seksi --}}
            <div class="mx-auto max-w-2xl text-center">
                <p class="inline-flex items-center gap-1.5 rounded-full bg-forest-100 px-3.5 py-1 text-[11px] font-extrabold uppercase tracking-wider text-forest-800 dark:bg-emerald-500/15 dark:text-emerald-300">
                    <i data-lucide="store" class="h-3.5 w-3.5" aria-hidden="true"></i> Katalog Lengkap Loket
                </p>
                <h2 id="judul-layanan-digital" class="mt-3 font-heading text-2xl font-extrabold tracking-tight text-forest-900 sm:text-3xl dark:text-slate-100">
                    Daftar Layanan Pembayaran di Loket BUMDes
                </h2>
                <p class="mt-2 text-sm leading-relaxed text-ink-500 dark:text-slate-400">
                    Pilih layanan melalui tombol WhatsApp &amp; informasi seluruh layanan di loket BUMDes.
                </p>
            </div>

            @if ($digitalServices->isNotEmpty())
                {{-- Katalog interaktif: pencarian + filter kategori (Alpine) --}}
                <div x-data="{
                        q: '',
                        f: 'semua',
                        items: @js($digitalServices->map(fn ($s) => [
                            'group' => $s->categoryEnum()->filterGroup(),
                            'text' => mb_strtolower(($s->name ?? '').' '.($s->description ?? '').' '.($s->operators ?? '')),
                        ])),
                        visible(i) {
                            const it = this.items[i]
                            return (this.f === 'semua' || it.group === this.f)
                                && (this.q === '' || it.text.includes(this.q.toLowerCase()))
                        }
                    }">

                    {{-- Pencarian + chip filter --}}
                    <div class="mt-8 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                        <div class="relative w-full lg:max-w-xs">
                            <i data-lucide="search" class="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" aria-hidden="true"></i>
                            <input type="search" x-model="q"
                                   class="input w-full pl-10"
                                   placeholder="Cari layanan, misal PLN, DANA, BPJS"
                                   aria-label="Cari layanan loket">
                        </div>
                        <div class="flex flex-wrap gap-2" role="group" aria-label="Filter kategori layanan">
                            <button type="button" @click="f = 'semua'"
                                    class="rounded-full px-4 py-1.5 text-xs font-bold transition-all duration-200 ring-1"
                                    :class="f === 'semua'
                                        ? 'bg-forest-700 text-white ring-forest-700'
                                        : 'bg-white text-ink-600 ring-clay-200 hover:ring-forest-400 dark:bg-slate-800 dark:text-slate-200 dark:ring-slate-600'"
                                    :aria-pressed="f === 'semua'">Semua Layanan</button>
                            @php
                                $presentGroups = $digitalServices->map(fn ($s) => $s->categoryEnum()->filterGroup())->unique();
                                $chips = collect(\App\Enums\DigitalServiceCategory::filterChips())
                                    ->filter(fn ($label, $key) => $presentGroups->contains($key));
                            @endphp
                            @foreach ($chips as $chipKey => $chipLabel)
                                <button type="button" @click="f = '{{ $chipKey }}'"
                                        class="rounded-full px-4 py-1.5 text-xs font-bold transition-all duration-200 ring-1"
                                        :class="f === '{{ $chipKey }}'
                                            ? 'bg-forest-700 text-white ring-forest-700'
                                            : 'bg-white text-ink-600 ring-clay-200 hover:ring-forest-400 dark:bg-slate-800 dark:text-slate-200 dark:ring-slate-600'"
                                        :aria-pressed="f === '{{ $chipKey }}'">{{ $chipLabel }}</button>
                            @endforeach
                        </div>
                    </div>

                    {{-- Grid kartu layanan (server-rendered; tampil semua tanpa JS) --}}
                    <div class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3" role="list">
                        @foreach ($digitalServices as $service)
                            @php($cat = $service->categoryEnum())
                            <div role="listitem"
                                 x-show="visible({{ $loop->index }})"
                                 class="group flex flex-col rounded-2xl border border-clay-200 bg-white p-5 transition-all duration-300 hover:-translate-y-1 hover:border-forest-300 hover:shadow-lg dark:border-slate-700 dark:bg-slate-900 dark:hover:border-emerald-500/60">
                                <div class="flex items-start gap-3">
                                    <span class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl {{ $cat->iconClass() }}" aria-hidden="true">
                                        <i data-lucide="{{ $cat->icon() }}" class="h-5.5 w-5.5"></i>
                                    </span>
                                    <div class="min-w-0">
                                        <h3 class="flex flex-wrap items-center gap-1.5 font-heading font-bold leading-snug text-forest-900 dark:text-slate-100">
                                            {{ $service->name }}
                                            @if ($service->is_popular)
                                                <span class="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-extrabold uppercase tracking-wide text-amber-800 ring-1 ring-amber-300/60 dark:bg-amber-500/15 dark:text-amber-300 dark:ring-amber-500/40">Populer</span>
                                            @endif
                                        </h3>
                                        @if ($service->description)
                                            <p class="mt-1 text-sm font-semibold text-ink-700 dark:text-slate-300">{{ $service->description }}</p>
                                        @endif
                                    </div>
                                </div>

                                @if ($service->operators)
                                    <p class="mt-2 text-xs text-ink-500 dark:text-slate-400">Contoh: {{ $service->operators }}</p>
                                @endif

                                @if ($service->price_note)
                                    <p class="mt-2 text-xs font-semibold text-amber-700 dark:text-amber-300">{{ $service->price_note }}</p>
                                @endif

                                <div class="mt-auto flex items-center justify-between gap-2 border-t border-clay-100 pt-3 dark:border-slate-700">
                                    @if ($service->is_available)
                                        <span class="inline-flex items-center gap-1.5 text-xs font-bold text-forest-700 dark:text-emerald-400">
                                            <i data-lucide="check-circle-2" class="h-4 w-4" aria-hidden="true"></i> Tersedia di Loket
                                        </span>
                                    @else
                                        <span class="inline-flex items-center gap-1.5 text-xs font-bold text-amber-700 dark:text-amber-300">
                                            <i data-lucide="clock" class="h-4 w-4" aria-hidden="true"></i> Segera Hadir
                                        </span>
                                    @endif
                                    @if ($wa)
                                        <a href="https://wa.me/{{ $wa }}?text={{ rawurlencode('Halo, saya ingin bertanya tentang layanan '.$service->name.' di Loket BUMDes.') }}"
                                           target="_blank" rel="noopener noreferrer"
                                           class="inline-flex items-center gap-1 text-xs font-bold text-forest-700 hover:underline dark:text-emerald-400">
                                            <i data-lucide="message-circle" class="h-3.5 w-3.5" aria-hidden="true"></i> Tanya via WhatsApp
                                        </a>
                                    @endif
                                </div>
                            </div>
                        @endforeach
                    </div>

                    {{-- Tanpa hasil pencarian --}}
                    <p x-cloak x-show="! items.some((it, i) => visible(i))"
                       class="mt-6 rounded-2xl border border-clay-200 bg-clay-50 p-6 text-center text-sm text-ink-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400">
                        Tidak ada layanan yang cocok dengan pencarian. Coba kata kunci lain, atau tanyakan langsung ke petugas loket.
                    </p>

                    {{-- Panduan cara bertransaksi --}}
                    <div class="mt-10 rounded-2xl bg-clay-50 p-6 sm:p-8 dark:bg-slate-800/60">
                        <h3 class="text-center font-heading text-xl font-extrabold text-forest-900 dark:text-slate-100">Cara Mudah Bertransaksi di Loket BUMDes</h3>
                        <div class="mt-6 grid gap-6 sm:grid-cols-3">
                            @foreach ([
                                ['title' => 'Sampaikan Nomor & Pilihan', 'desc' => 'Sebutkan nomor tujuan (nomor HP, ID pelanggan, nomor peserta) dan nominal yang diinginkan.'],
                                ['title' => 'Datang ke Loket / Konfirmasi WA', 'desc' => 'Datang langsung ke loket BUMDes, atau chat WhatsApp petugas terlebih dahulu.'],
                                ['title' => 'Terima Struk Bukti Resmi', 'desc' => 'Transaksi diproses di loket, Anda menerima struk resmi sebagai bukti.'],
                            ] as $stepIndex => $step)
                                <div class="flex items-start gap-3">
                                    <span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-forest-700 font-heading text-sm font-extrabold text-white" aria-hidden="true">{{ $stepIndex + 1 }}</span>
                                    <div>
                                        <p class="font-bold text-forest-900 dark:text-slate-100">{{ $step['title'] }}</p>
                                        <p class="mt-1 text-sm leading-relaxed text-ink-500 dark:text-slate-400">{{ $step['desc'] }}</p>
                                    </div>
                                </div>
                            @endforeach
                        </div>
                    </div>
                </div>
            @else
                <p class="mt-8 rounded-2xl border border-clay-200 bg-clay-50 p-6 text-center text-sm text-ink-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400">
                    Daftar layanan loket akan segera diperbarui pengelola. Untuk kebutuhan listrik, pulsa, e-wallet, dan layanan lainnya, silakan hubungi loket BUMDes terlebih dahulu.
                </p>
            @endif

            <p class="mt-6 text-center text-[11px] leading-relaxed text-ink-400 dark:text-slate-500">
                Catatan: layanan di atas bersifat informasi — pembayaran dilakukan langsung di loket BUMDes, bukan pembayaran daring di website.
            </p>
        </div>
    </div>
</section>
