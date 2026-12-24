@php($category = $category ?? null)

<div>
    <label for="uc-name" class="label">Nama <span class="text-red-600">*</span></label>
    <input id="uc-name" name="name" value="{{ old('name', $category?->name) }}" required minlength="3" maxlength="100" class="input" aria-required="true">
</div>
<div>
    <label for="uc-description" class="label">Deskripsi</label>
    <textarea id="uc-description" name="description" rows="3" maxlength="1000" class="textarea min-h-16">{{ old('description', $category?->description) }}</textarea>
</div>
<div class="grid grid-cols-2 gap-4">
    <div>
        <label for="uc-sort" class="label">Urutan</label>
        <input id="uc-sort" name="sort_order" type="number" min="0" max="999" value="{{ old('sort_order', $category?->sort_order ?? 0) }}" class="input">
    </div>
    <label class="flex items-center gap-2 pt-7 text-sm font-semibold">
        <input type="checkbox" name="is_active" value="1" @checked(old('is_active', $category?->is_active ?? true)) class="h-4 w-4 rounded border-clay-300 text-forest-700">
        Aktif
    </label>
</div>
