{{--
    Seksi promosi LAYANAN DIGITAL HARIAN (informatif — BUKAN transaksi online).
    Isi dikelola Super Admin (panel → Layanan Digital). Warga dilayani langsung
    di kios BUMDes atau bertanya via WhatsApp petugas (tombol muncul bila nomor
    WhatsApp sudah diisi di Pengaturan). Posisi: beranda setelah produk unggulan,
    dan halaman /layanan.
    $digitalServices: koleksi App\Models\DigitalService (active + ordered).
    $compact: opsional — true saat dipakai di halaman /layanan (padding lebih kecil).
--}}
@php($compact = $compact ?? false)
<section class="{{ $compact ? 'py-10' : 'py-16' }} relative overflow-hidden bg-gradient-to-br from-forest-800 via-forest-700 to-teal-700 text-white"
         aria-labelledby="judul-layanan-digital">
    {{-- Ornamen latar lembut --}}
    <div class="pointer-events-none absolute inset-0 opacity-20" aria-hidden="true">
        <svg class="absolute -left-16 -top-16 h-72 w-72" viewBox="0 0 200 200" fill="currentColor">
            <circle cx="100" cy="100" r="90"/>
        </svg>
        <svg class="absolute -bottom-24 -right-16 h-96 w-96" viewBox="0 0 200 200" fill="currentColor">
            <circle cx="100" cy="100" r="90"/>
        </svg>
    </div>

    <div class="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div class="mx-auto max-w-2xl text-center">
            <p class="inline-flex items-center gap-2 rounded-full bg-white/15 px-4 py-1.5 text-xs font-bold uppercase tracking-wider ring-1 ring-white/25">
                <i data-lucide="smartphone" class="h-3.5 w-3.5" aria-hidden="true"></i> Layanan Digital Harian
            </p>
            <h2 id="judul-layanan-digital" class="mt-4 font-heading text-3xl font-extrabold tracking-tight sm:text-4xl">
                Pulsa, Token Listrik, E-Wallet &amp; lainnya — semua ada di BUMDes
            </h2>
            <p class="mt-3 text-base leading-relaxed text-emerald-50/90">
                Beli pulsa dan paket data semua operator, token listrik PLN, top up e-wallet
                (DANA, GoPay, OVO, GrabPay, ShopeePay), bayar BPJS, internet/TV kabel,
                sampai top up game. {{ $compact ? 'Dilayani langsung di kios BUMDes.' : 'Datang langsung ke kios BUMDes Desa Banyubening — cepat dan mudah.' }}
            </p>
        </div>

        @if ($digitalServices->isNotEmpty())
            <div class="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                @foreach ($digitalServices as $service)
                    @php($cat = $service->categoryEnum())
                    <div class="group relative overflow-hidden rounded-2xl bg-white/10 p-5 ring-1 ring-white/20 backdrop-blur-sm transition-all duration-300 hover:-translate-y-1.5 hover:bg-white/15 hover:shadow-xl hover:ring-white/40">
                        <div class="flex items-start gap-3">
                            <span class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl {{ $cat->iconClass() }}" aria-hidden="true">
                                <i data-lucide="{{ $cat->icon() }}" class="h-5.5 w-5.5"></i>
                            </span>
                            <div class="min-w-0">
                                <h3 class="font-heading font-bold leading-snug">{{ $service->name }}</h3>
                                <p class="mt-0.5 text-[11px] font-bold uppercase tracking-wider text-emerald-100/80">{{ $cat->label() }}</p>
                            </div>
                        </div>

                        @if ($service->operators)
                            <div class="mt-3 flex flex-wrap gap-1.5">
                                @foreach (array_map('trim', explode(',', $service->operators)) as $operator)
                                    @if ($operator !== '')
                                        <span class="rounded-full bg-white/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-50 ring-1 ring-white/20">{{ $operator }}</span>
                                    @endif
                                @endforeach
                            </div>
                        @endif

                        @if ($service->description)
                            <p class="mt-2.5 text-sm leading-relaxed text-emerald-50/80">{{ $service->description }}</p>
                        @endif

                        @if ($service->price_note)
                            <p class="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-amber-400/15 px-2.5 py-1 text-xs font-bold text-amber-200 ring-1 ring-amber-300/30">
                                <i data-lucide="receipt" class="h-3.5 w-3.5" aria-hidden="true"></i> {{ $service->price_note }}
                            </p>
                        @endif
                    </div>
                @endforeach
            </div>
        @else
            <p class="mt-10 rounded-2xl bg-white/10 p-6 text-center text-sm text-emerald-50/80 ring-1 ring-white/20">
                Daftar layanan digital akan segera diperbarui pengelola. Untuk kebutuhan pulsa, token listrik,
                dan layanan digital lainnya, silakan hubungi kios BUMDes terlebih dahulu.
            </p>
        @endif

        {{-- CTA WhatsApp (tampil hanya bila nomor resmi diisi Super Admin) --}}
        @if (wa_number(setting('contact_whatsapp')))
            @php($wa = wa_number(setting('contact_whatsapp')))
            <div class="mt-10 flex flex-col items-center gap-3 text-center sm:flex-row sm:justify-center">
                <a href="https://wa.me/{{ $wa }}?text={{ rawurlencode('Halo, saya ingin bertanya tentang layanan digital BUMDes (pulsa/token listrik/e-wallet).') }}"
                   target="_blank" rel="noopener noreferrer"
                   class="inline-flex items-center gap-2 rounded-full bg-white px-6 py-3 font-heading font-bold text-forest-800 shadow-lg transition-all duration-300 hover:scale-105 hover:shadow-xl">
                    <i data-lucide="message-circle" class="h-5 w-5" aria-hidden="true"></i>
                    Tanyakan via WhatsApp
                </a>
                <p class="text-xs text-emerald-100/70">Dilayani saat jam operasional kios BUMDes.</p>
            </div>
        @endif

        <p class="mt-6 text-center text-[11px] leading-relaxed text-emerald-100/60">
            Catatan: layanan di atas bersifat informasi — pembayaran dilakukan langsung di kios BUMDes, bukan pembayaran daring di website.
        </p>
    </div>
</section>
