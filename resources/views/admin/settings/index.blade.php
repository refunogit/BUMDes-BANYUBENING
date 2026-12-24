@extends('layouts.admin')

@section('title', 'Pengaturan')

@section('content')
    <h1 class="text-2xl font-extrabold">Pengaturan Situs</h1>
    <p class="mt-1 text-sm text-ink-500">Identitas, kontak, legalitas &amp; SEO. Nilai bertanda <strong>TODO: KONFIRMASI BUMDes</strong> wajib diganti dengan data resmi sebelum go-live.</p>

    <form method="POST" action="{{ route('admin.settings.update') }}" enctype="multipart/form-data" class="mt-6 space-y-6">
        @csrf @method('PUT')

        @foreach ($groups as $groupName => $settings)
            <div class="card p-6">
                <h2 class="font-bold capitalize">{{ ['identity' => 'Identitas Situs', 'contact' => 'Kontak & Media Sosial', 'legal' => 'Legalitas', 'seo' => 'SEO', 'system' => 'Sistem (Logo, Favicon, Hero)', 'announcement' => 'Pengumuman & Running Text', 'complaint' => 'Aduan (Google Form)', 'seasonal' => 'Tema Hari Besar Otomatis', 'electricity' => 'Layanan Listrik'][$groupName] ?? ucfirst($groupName) }}</h2>
                <div class="mt-5 grid gap-5 sm:grid-cols-2">
                    @foreach ($settings as $setting)
                        <div @class(['sm:col-span-2' => $setting->type === 'textarea'])>
                            <label for="setting-{{ $setting->id }}" class="label">
                                {{ $setting->label ?? $setting->key }}
                                @unless ($setting->is_public) <span class="badge-neutral ml-1">internal</span> @endunless
                            </label>

                            @if ($setting->type === 'textarea')
                                <textarea id="setting-{{ $setting->id }}" name="settings[{{ $setting->key }}]" rows="3" class="textarea">{{ old('settings.'.$setting->key, $setting->value) }}</textarea>
                            @elseif ($setting->type === 'toggle')
                                <label class="flex items-center gap-3">
                                    <input type="hidden" name="settings[{{ $setting->key }}]" value="0">
                                    <input type="checkbox" name="settings[{{ $setting->key }}]" value="1"
                                           {{ old('settings.'.$setting->key, $setting->value) === '1' ? 'checked' : '' }}
                                           class="h-5 w-5 rounded border-clay-300 text-forest-700">
                                    <span class="text-sm font-semibold">{{ old('settings.'.$setting->key, $setting->value) === '1' ? 'ON — aktif' : 'OFF — mati' }}</span>
                                </label>
                            @elseif ($setting->type === 'image')
                                @include('admin.components.image-uploader', [
                                    'name' => 'files['.$setting->key.']',
                                    'label' => 'Ganti gambar',
                                    'current' => $setting->value,
                                    'accept' => '.jpg,.jpeg,.png,.webp,.svg',
                                    'hint' => 'JPG/PNG/WebP/SVG, otomatis dikompresi (maks lebar 1200px, WebP 80%).',
                                ])
                            @elseif ($setting->type === 'email')
                                <input id="setting-{{ $setting->id }}" type="email" name="settings[{{ $setting->key }}]" value="{{ old('settings.'.$setting->key, $setting->value) }}" class="input">
                            @elseif ($setting->type === 'url')
                                <input id="setting-{{ $setting->id }}" type="url" name="settings[{{ $setting->key }}]" value="{{ old('settings.'.$setting->key, $setting->value) }}" placeholder="https://..." class="input">
                            @else
                                <input id="setting-{{ $setting->id }}" type="text" name="settings[{{ $setting->key }}]" value="{{ old('settings.'.$setting->key, $setting->value) }}" class="input">
                            @endif

                            @if (str_contains((string) $setting->value, 'TODO:'))
                                <p class="mt-2 text-xs font-bold text-amber-700">Nilai ini masih placeholder — TODO: KONFIRMASI BUMDes.</p>
                            @endif
                        </div>
                    @endforeach
                </div>
            </div>
        @endforeach

        <button type="submit" class="btn-primary"><i data-lucide="save" class="h-4 w-4"></i> Simpan Semua Pengaturan</button>
    </form>
@endsection
