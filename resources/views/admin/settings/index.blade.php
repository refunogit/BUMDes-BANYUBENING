@extends('layouts.admin')

@section('title', 'Pengaturan')

@section('content')
    <h1 class="text-2xl font-extrabold">Pengaturan Situs</h1>
    <p class="mt-1 text-sm text-ink-500">Identitas, kontak, legalitas &amp; SEO. Nilai bertanda <strong>TODO: KONFIRMASI BUMDes</strong> wajib diganti dengan data resmi sebelum go-live.</p>

    <form method="POST" action="{{ route('admin.settings.update') }}" enctype="multipart/form-data" class="mt-6 space-y-6">
        @csrf @method('PUT')

        @foreach ($groups as $groupName => $settings)
            <div class="card p-6">
                <h2 class="font-bold capitalize">{{ ['identity' => 'Identitas', 'contact' => 'Kontak', 'legal' => 'Legalitas', 'seo' => 'SEO', 'system' => 'Sistem'][$groupName] ?? ucfirst($groupName) }}</h2>
                <div class="mt-5 grid gap-5 sm:grid-cols-2">
                    @foreach ($settings as $setting)
                        <div @class(['sm:col-span-2' => $setting->type === 'textarea'])>
                            <label for="setting-{{ $setting->id }}" class="label">
                                {{ $setting->label ?? $setting->key }}
                                @unless ($setting->is_public) <span class="badge-neutral ml-1">internal</span> @endunless
                            </label>

                            @if ($setting->type === 'textarea')
                                <textarea id="setting-{{ $setting->id }}" name="settings[{{ $setting->key }}]" rows="3" class="textarea">{{ old('settings.'.$setting->key, $setting->value) }}</textarea>
                            @elseif ($setting->type === 'image')
                                @if ($setting->value)
                                    <img src="{{ FileUpload::url($setting->value) }}" alt="Nilai saat ini" class="mb-2 h-20 rounded-lg object-contain">
                                @endif
                                <input type="file" name="files[{{ $setting->key }}]" accept=".jpg,.jpeg,.png,.webp,.svg" class="w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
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
