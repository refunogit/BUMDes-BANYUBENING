@php($statistic = $statistic ?? null)

<div>
    <label class="label">Label <span class="text-red-600">*</span></label>
    <input name="label" value="{{ old('label', $statistic?->label) }}" required minlength="3" maxlength="100" class="input" placeholder="mis. Unit Usaha Aktif" aria-required="true">
    @error('label') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
</div>
<div>
    <label class="label">Nilai <span class="text-red-600">*</span></label>
    <input name="nilai" type="number" min="0" max="9999999" value="{{ old('nilai', $statistic?->nilai ?? 0) }}" required class="input" aria-required="true">
    @error('nilai') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
</div>
<div>
    <label class="label">Urutan</label>
    <input name="urutan" type="number" min="0" max="999" value="{{ old('urutan', $statistic?->urutan ?? 0) }}" class="input">
    @error('urutan') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
</div>
