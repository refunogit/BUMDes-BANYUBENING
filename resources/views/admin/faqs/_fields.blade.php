@php($faq = $faq ?? null)

<div>
    <label class="label">Pertanyaan <span class="text-red-600">*</span></label>
    <input name="pertanyaan" value="{{ old('pertanyaan', $faq?->pertanyaan) }}" required minlength="5" maxlength="200" class="input" aria-required="true">
    @error('pertanyaan') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
</div>
<div>
    <label class="label">Jawaban <span class="text-red-600">*</span></label>
    <textarea name="jawaban" rows="4" required minlength="5" maxlength="2000" class="textarea" aria-required="true">{{ old('jawaban', $faq?->jawaban) }}</textarea>
    @error('jawaban') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
</div>
<div>
    <label class="label">Urutan</label>
    <input name="urutan" type="number" min="0" max="999" value="{{ old('urutan', $faq?->urutan ?? 0) }}" class="input">
    @error('urutan') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
</div>
