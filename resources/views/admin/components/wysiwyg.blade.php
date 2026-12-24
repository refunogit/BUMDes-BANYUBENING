{{--
    Editor rich text gaya Word (tanpa paket eksternal, gratis).
    Toolbar: keluarga font, ukuran huruf, warna huruf, tebal/miring/garis bawah/
    coret, heading H2-H4 + kutipan, daftar bullet/angka, rata kiri/tengah/kanan/
    penuh, tautan, hapus format, undo/redo.
    Isi disanitasi ulang di server (HtmlSanitizer) — aman dari XSS.
    Props: name (wajib), value, placeholder, minHeight.
    Tanpa JS: textarea tersembunyi tetap membawa nilai awal (fallback aman).
--}}
@props([
    'name',
    'value' => '',
    'placeholder' => 'Tulis di sini — gunakan toolbar untuk memformat (font, ukuran, warna, rata, daftar)',
    'minHeight' => 'min-h-44',
])
@php($initial = \App\Support\HtmlSanitizer::clean(old($name, $value)))

<div x-data="wysiwyg({ value: @js($initial), placeholder: @js($placeholder) })" class="wysiwyg">
    {{-- Toolbar gaya tab menu Word --}}
    <div class="flex flex-wrap items-center gap-1 rounded-t-xl border border-clay-300 border-b-0 bg-clay-50 px-2 py-1.5 dark:border-slate-600 dark:border-b-0 dark:bg-slate-800" role="toolbar" aria-label="Format teks">
        <select @change="exec('fontName', $event.target.value); $event.target.value = ''" @mousedown.stop
                class="select h-8 max-w-36 py-0 text-xs" aria-label="Jenis huruf">
            <option value="" selected>Font</option>
            @php($fontOptions = [
            'Arial, Helvetica, sans-serif' => 'Arial',
            'Georgia, serif' => 'Georgia',
            "'Times New Roman', serif" => 'Times New Roman',
            "'Courier New', monospace" => 'Courier New',
            'Verdana, sans-serif' => 'Verdana',
        ])
        @foreach ($fontOptions as $fontValue => $fontLabel)
                <option value="{{ $fontValue }}">{{ $fontLabel }}</option>
            @endforeach
        </select>

        <select @change="exec('fontSize', $event.target.value); $event.target.value = ''" @mousedown.stop
                class="select h-8 max-w-28 py-0 text-xs" aria-label="Ukuran huruf">
            <option value="" selected>Ukuran</option>
            @foreach ([1 => 'Sangat kecil', 2 => 'Kecil', 3 => 'Normal', 4 => 'Sedang', 5 => 'Besar', 6 => 'Sangat besar', 7 => 'Raksasa'] as $sizeValue => $sizeLabel)
                <option value="{{ $sizeValue }}">{{ $sizeLabel }}</option>
            @endforeach
        </select>

        <label class="relative inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-lg ring-1 ring-clay-300 hover:bg-white dark:ring-slate-600 dark:hover:bg-slate-700" title="Warna huruf">
            <i data-lucide="palette" class="h-4 w-4 text-ink-500 dark:text-slate-300" aria-hidden="true"></i>
            <input type="color" @change="exec('foreColor', $event.target.value)" @mousedown.stop
                   class="absolute inset-0 h-full w-full cursor-pointer opacity-0" aria-label="Pilih warna huruf">
        </label>

        <span class="mx-1 h-6 w-px bg-clay-300 dark:bg-slate-600" aria-hidden="true"></span>

        <button type="button" @mousedown.prevent="exec('bold')" class="wysiwyg-btn" title="Tebal (Ctrl+B)"><b>B</b></button>
        <button type="button" @mousedown.prevent="exec('italic')" class="wysiwyg-btn" title="Miring (Ctrl+I)"><i>I</i></button>
        <button type="button" @mousedown.prevent="exec('underline')" class="wysiwyg-btn" title="Garis bawah (Ctrl+U)"><u>U</u></button>
        <button type="button" @mousedown.prevent="exec('strikeThrough')" class="wysiwyg-btn" title="Coret"><s>S</s></button>

        <span class="mx-1 h-6 w-px bg-clay-300 dark:bg-slate-600" aria-hidden="true"></span>

        <select @change="exec('formatBlock', $event.target.value); refreshBlock()" @mousedown.stop
                class="select h-8 max-w-44 py-0 text-xs" aria-label="Gaya paragraf">
            @foreach (['p' => 'Teks biasa', 'h2' => 'Judul besar (H2)', 'h3' => 'Judul sedang (H3)', 'h4' => 'Judul kecil (H4)', 'blockquote' => 'Kutipan'] as $blockValue => $blockLabel)
                <option value="{{ $blockValue }}">{{ $blockLabel }}</option>
            @endforeach
        </select>

        <button type="button" @mousedown.prevent="exec('insertUnorderedList')" class="wysiwyg-btn" title="Daftar bullet"><i data-lucide="list" class="h-4 w-4" aria-hidden="true"></i></button>
        <button type="button" @mousedown.prevent="exec('insertOrderedList')" class="wysiwyg-btn" title="Daftar bernomor"><i data-lucide="list-ordered" class="h-4 w-4" aria-hidden="true"></i></button>

        <span class="mx-1 h-6 w-px bg-clay-300 dark:bg-slate-600" aria-hidden="true"></span>

        <button type="button" @mousedown.prevent="exec('justifyLeft')" class="wysiwyg-btn" title="Rata kiri"><i data-lucide="align-left" class="h-4 w-4" aria-hidden="true"></i></button>
        <button type="button" @mousedown.prevent="exec('justifyCenter')" class="wysiwyg-btn" title="Rata tengah"><i data-lucide="align-center" class="h-4 w-4" aria-hidden="true"></i></button>
        <button type="button" @mousedown.prevent="exec('justifyRight')" class="wysiwyg-btn" title="Rata kanan"><i data-lucide="align-right" class="h-4 w-4" aria-hidden="true"></i></button>
        <button type="button" @mousedown.prevent="exec('justifyFull')" class="wysiwyg-btn" title="Rata penuh"><i data-lucide="align-justify" class="h-4 w-4" aria-hidden="true"></i></button>

        <span class="mx-1 h-6 w-px bg-clay-300 dark:bg-slate-600" aria-hidden="true"></span>

        <button type="button" @mousedown.prevent="addLink()" class="wysiwyg-btn" title="Sisipkan tautan"><i data-lucide="link" class="h-4 w-4" aria-hidden="true"></i></button>
        <button type="button" @mousedown.prevent="exec('unlink')" class="wysiwyg-btn" title="Lepas tautan"><i data-lucide="link-2-off" class="h-4 w-4" aria-hidden="true"></i></button>
        <button type="button" @mousedown.prevent="exec('removeFormat')" class="wysiwyg-btn" title="Hapus format"><i data-lucide="eraser" class="h-4 w-4" aria-hidden="true"></i></button>

        <span class="mx-1 h-6 w-px bg-clay-300 dark:bg-slate-600" aria-hidden="true"></span>

        <button type="button" @mousedown.prevent="exec('undo')" class="wysiwyg-btn" title="Batal (Undo)"><i data-lucide="undo-2" class="h-4 w-4" aria-hidden="true"></i></button>
        <button type="button" @mousedown.prevent="exec('redo')" class="wysiwyg-btn" title="Ulangi (Redo)"><i data-lucide="redo-2" class="h-4 w-4" aria-hidden="true"></i></button>
    </div>

    {{-- Area tulis --}}
    <div x-ref="editor"
         class="wysiwyg-editor {{ $minHeight }}"
         contenteditable="true"
         data-placeholder="{{ $placeholder }}"
         x-on:input="onInput"
         x-on:blur="sync"
         x-on:keyup="refreshBlock"
         x-on:mouseup="refreshBlock"
         role="textbox" aria-multiline="true">{!! $initial !!}</div>

    {{-- Nilai untuk tanpa-JS & sinkronisasi form --}}
    <textarea x-ref="source" name="{{ $name }}" class="sr-only" tabindex="-1" aria-hidden="true">{{ old($name, $value) }}</textarea>
</div>
