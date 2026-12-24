@php
    $siteName = setting('site_name', '');
@endphp

<footer class="mt-16 bg-forest-900 text-forest-50">
    <div class="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:grid-cols-2 sm:px-6 lg:grid-cols-4 lg:px-8">
        <div class="sm:col-span-2 lg:col-span-1">
            @if ($siteName) <p class="text-lg font-bold">{{ $siteName }}</p> @endif
            <p class="mt-3 text-sm leading-relaxed text-forest-100/90">{{ setting('tagline') }}</p>
            <p class="mt-4 text-xs text-forest-100/70">{{ setting('footer_note') }}</p>
        </div>

        <div>
            <p class="text-sm font-semibold uppercase tracking-wider text-forest-200">Tautan</p>
            <ul class="mt-3 space-y-2 text-sm">
                <li><a class="hover:underline underline-offset-2" href="{{ route('units.index') }}">Unit Usaha</a></li>
                <li><a class="hover:underline underline-offset-2" href="{{ route('products.index') }}">Katalog Produk</a></li>
                <li><a class="hover:underline underline-offset-2" href="{{ route('posts.index') }}">Informasi</a></li>
                <li><a class="hover:underline underline-offset-2" href="{{ route('statistics.index') }}">Infografis</a></li>
                <li><a class="hover:underline underline-offset-2" href="{{ route('documents.index') }}">Dokumen</a></li>
            </ul>
        </div>

        <div>
            <p class="text-sm font-semibold uppercase tracking-wider text-forest-200">Kontak</p>
            <ul class="mt-3 space-y-2 text-sm text-forest-100/90">
                <li class="flex gap-2"><i data-lucide="map-pin" class="h-4 w-4 shrink-0" aria-hidden="true"></i> {{ setting('contact_address', 'Alamat belum dikonfirmasi') }}</li>
                <li class="flex gap-2"><i data-lucide="phone" class="h-4 w-4 shrink-0" aria-hidden="true"></i> {{ setting('contact_phone', 'Telepon belum dikonfirmasi') }}</li>
                @if (wa_number(setting('contact_whatsapp')))
                    <li class="flex gap-2"><i data-lucide="message-circle" class="h-4 w-4 shrink-0" aria-hidden="true"></i> WhatsApp: {{ setting('contact_whatsapp') }}</li>
                @endif
                <li class="flex gap-2"><i data-lucide="mail" class="h-4 w-4 shrink-0" aria-hidden="true"></i> {{ setting('contact_email', 'Email belum dikonfirmasi') }}</li>
            </ul>
        </div>

        <div>
            <p class="text-sm font-semibold uppercase tracking-wider text-forest-200">Media Sosial</p>
            <ul class="mt-3 space-y-2 text-sm">
                @if (setting('social_facebook'))
                    <li><a class="hover:underline underline-offset-2" href="{{ setting('social_facebook') }}" rel="noopener noreferrer">Facebook</a></li>
                @endif
                @if (setting('social_instagram'))
                    <li><a class="hover:underline underline-offset-2" href="{{ setting('social_instagram') }}" rel="noopener noreferrer">Instagram</a></li>
                @endif
                @if (setting('social_youtube'))
                    <li><a class="hover:underline underline-offset-2" href="{{ setting('social_youtube') }}" rel="noopener noreferrer">YouTube</a></li>
                @endif
                @if (! setting('social_facebook') && ! setting('social_instagram') && ! setting('social_youtube'))
                    <li class="text-forest-100/70">Belum tersedia</li>
                @endif
            </ul>
        </div>
    </div>

    <div class="border-t border-forest-800">
        <div class="mx-auto flex max-w-7xl flex-col gap-2 px-4 py-4 text-xs text-forest-100/80 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
            <p>&copy; {{ date('Y') }} @if($siteName) {{ $siteName }} &middot; @endif Seluruh hak cipta.</p>
            <p><a href="{{ route('login') }}" class="underline underline-offset-2 hover:text-white">Panel pengelola</a></p>
        </div>
    </div>
</footer>
