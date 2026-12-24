<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Support\HtmlSanitizer;
use App\Http\Requests\UnitRequest;
use App\Models\AuditLog;
use App\Models\Unit;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class UnitController extends Controller
{
    public function index(Request $request): View
    {
        $units = Unit::query()
            ->with('unitCategory:id,name')
            ->withCount('products')
            ->when($request->filled('q'), fn ($q) => $q->where('name', 'like', '%'.$request->string('q').'%'))
            ->when($request->filled('category'), fn ($q) => $q->where('unit_category_id', $request->integer('category')))
            ->orderBy('sort_order')
            ->paginate(12)
            ->withQueryString();

        return view('admin.units.index', [
            'units' => $units,
            'categories' => \App\Models\UnitCategory::query()->orderBy('sort_order')->get(['id', 'name']),
        ]);
    }

    public function create(): View
    {
        return view('admin.units.form', [
            'unit' => new Unit(['is_active' => true]),
            'categories' => \App\Models\UnitCategory::query()->where('is_active', true)->orderBy('sort_order')->get(),
        ]);
    }

    public function store(UnitRequest $request): RedirectResponse
    {
        $unit = Unit::query()->create($this->prepare($request));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'unit.created',
            'subject_type' => 'unit',
            'subject_id' => $unit->id,
            'description' => 'Membuat unit usaha: '.$unit->name,
        ]);

        return redirect()->route('admin.units.index')->with('status', 'Unit usaha berhasil dibuat.');
    }

    public function edit(Unit $unit): View
    {
        return view('admin.units.form', [
            'unit' => $unit,
            'categories' => \App\Models\UnitCategory::query()->where('is_active', true)->orderBy('sort_order')->get(),
        ]);
    }

    public function update(UnitRequest $request, Unit $unit): RedirectResponse
    {
        $unit->update($this->prepare($request, $unit));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'unit.updated',
            'subject_type' => 'unit',
            'subject_id' => $unit->id,
            'description' => 'Memperbarui unit usaha: '.$unit->name,
        ]);

        return redirect()->route('admin.units.index')->with('status', 'Unit usaha berhasil diperbarui.');
    }

    public function destroy(Request $request, Unit $unit): RedirectResponse
    {
        FileUpload::delete($unit->image);
        $unit->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'unit.deleted',
            'subject_type' => 'unit',
            'subject_id' => $unit->id,
            'description' => 'Menghapus unit usaha: '.$unit->name,
        ]);

        return redirect()->route('admin.units.index')->with('status', 'Unit usaha dihapus.');
    }

    private function prepare(UnitRequest $request, ?Unit $unit = null): array
    {
        $data = $request->safe()->except(['image']);
        $data['description'] = HtmlSanitizer::clean($data['description'] ?? null);

        if ($request->hasFile('image')) {
            $data['image'] = FileUpload::image($request->file('image'), 'units', $unit?->image);
        }

        return $data;
    }
}
