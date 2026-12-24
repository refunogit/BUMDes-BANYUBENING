@php($fieldService = $fieldService ?? null)

<div class="grid gap-4 sm:grid-cols-2">
    <div>
        <label class="label">Kategori <span class="text-red-600">*</span></label>
        <select name="category" required class="select">
            <option value="">— pilih kategori —</option>
            @foreach ($categories as $category)
                <option value="{{ $category['value'] }}" @selected(($fieldService?->category ?? old('category')) === $category['value'])>{{ $category['label'] }}</option>
            @endforeach
        </select>
    </div>
    <div>
        <label class="label">Nama layanan <span class="text-red-600">*</span></label>
        <input name="name" required maxlength="100" class="input" placeholder="mis. Pulsa All Operator" value="{{ $fieldService?->name ?? old('name') }}">
    </div>
    <div>
        <label class="label">Operator / penyedia <span class="text-xs text-ink-500">(pisah dengan koma)</span></label>
        <input name="operators" maxlength="255" class="input" placeholder="mis. Telkomsel, Indosat, XL, Tri, Smartfren" value="{{ $fieldService?->operators ?? old('operators') }}">
    </div>
    <div>
        <label class="label">Catatan biaya <span class="text-xs text-ink-500">(mis. biaya admin)</span></label>
        <input name="price_note" maxlength="100" class="input" placeholder="mis. Biaya admin menyesuaikan" value="{{ $fieldService?->price_note ?? old('price_note') }}">
    </div>
    <div class="sm:col-span-2">
        <label class="label">Deskripsi singkat</label>
        <textarea name="description" rows="2" maxlength="500" class="textarea" placeholder="Penjelasan singkat untuk pengunjung (opsional)">{{ $fieldService?->description ?? old('description') }}</textarea>
    </div>
    <div>
        <label class="label">Urutan tampil</label>
        <input name="urutan" type="number" min="0" max="999" class="input" value="{{ $fieldService?->urutan ?? old('urutan', 0) }}">
    </div>
    <div>
        <label class="label">Status tampil di publik</label>
        <select name="is_active" class="select">
            <option value="1" @selected(($fieldService?->is_active ?? true) === true)>Tampilkan</option>
            <option value="0" @selected(($fieldService?->is_active ?? true) === false)>Sembunyikan</option>
        </select>
    </div>
</div>
