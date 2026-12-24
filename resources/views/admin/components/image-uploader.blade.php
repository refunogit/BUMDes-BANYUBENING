@props([
    'name',
    'label' => 'Foto',
    'current' => null,   // path saat ini (relatif disk public)
    'accept' => '.jpg,.jpeg,.png,.webp',
    'required' => false,
    'hint' => 'JPG/PNG/WebP, otomatis dikompresi (maks lebar 1200px, WebP 80%).',
])

<div x-data="uploader({ current: '{{ $current ? FileUpload::url($current) : '' }}' })">
    <span class="label">{{ $label }}</span>

    <div class="rounded-xl border-2 border-dashed p-4 text-center transition-colors duration-200"
         :class="dragging ? 'border-emerald-500 bg-emerald-50/50' : 'border-clay-300'"
         @dragover.prevent="dragging = true"
         @dragleave.prevent="dragging = false"
         @drop.prevent="dragging = false; picked($event.dataTransfer.files)">
        <input type="file" name="{{ $name }}" accept="{{ $accept }}" x-ref="file"
               @change="picked($event.target.files)"
               @if ($required) required @endif
               class="hidden">

        @if ($current)
            <img src="{{ FileUpload::url($current) }}" alt="Gambar saat ini"
                 class="mx-auto max-h-48 rounded-xl object-contain" :class="preview && 'hidden'">
        @endif

        <img x-show="preview" :src="preview" alt="Pratinjau"
             class="{{ $current ? '' : 'mx-auto' }} max-h-48 rounded-xl object-contain" x-cloak>

        <div class="mt-3 flex flex-col items-center gap-2">
            <button type="button" class="btn-outline btn-sm" @click="$refs.file.click()">
                <i data-lucide="upload" class="h-4 w-4" aria-hidden="true"></i> Pilih Foto
            </button>
            <p class="text-xs text-ink-500">atau seret &amp; letakkan foto ke sini</p>
            <p class="text-xs font-semibold text-forest-700" x-show="info" x-cloak
               x-text="info ? `${info.width} × ${info.height} px · ${info.kb.toLocaleString('id-ID')} KB` : ''"></p>
            <p class="text-xs text-ink-500">{{ $hint }}</p>
        </div>
    </div>
</div>
