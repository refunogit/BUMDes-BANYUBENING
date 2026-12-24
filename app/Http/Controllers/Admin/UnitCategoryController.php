<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Http\Requests\UnitCategoryRequest;
use App\Models\AuditLog;
use App\Models\UnitCategory;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class UnitCategoryController extends Controller
{
    public function index(Request $request): View
    {
        $categories = UnitCategory::query()
            ->withCount('units')
            ->when($request->filled('q'), fn ($q) => $q->where('name', 'like', '%'.$request->string('q').'%'))
            ->orderBy('sort_order')
            ->paginate(15)
            ->withQueryString();

        return view('admin.unit-categories.index', ['categories' => $categories]);
    }

    public function store(UnitCategoryRequest $request): RedirectResponse
    {
        $category = UnitCategory::query()->create($request->validated());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'unit_category.created',
            'subject_type' => 'unit_category',
            'subject_id' => $category->id,
            'description' => 'Membuat kelompok unit: '.$category->name,
        ]);

        return redirect()->route('admin.unit-categories.index')->with('status', 'Kelompok unit berhasil dibuat.');
    }

    public function update(UnitCategoryRequest $request, UnitCategory $unitCategory): RedirectResponse
    {
        $unitCategory->update($request->validated());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'unit_category.updated',
            'subject_type' => 'unit_category',
            'subject_id' => $unitCategory->id,
            'description' => 'Memperbarui kelompok unit: '.$unitCategory->name,
        ]);

        return redirect()->route('admin.unit-categories.index')->with('status', 'Kelompok unit berhasil diperbarui.');
    }

    public function destroy(Request $request, UnitCategory $unitCategory): RedirectResponse
    {
        if ($unitCategory->units()->count() > 0) {
            return redirect()->back()->withErrors('Kelompok unit masih memiliki unit usaha. Pindahkan/hapus unit terlebih dahulu.');
        }

        $unitCategory->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'unit_category.deleted',
            'subject_type' => 'unit_category',
            'subject_id' => $unitCategory->id,
            'description' => 'Menghapus kelompok unit: '.$unitCategory->name,
        ]);

        return redirect()->route('admin.unit-categories.index')->with('status', 'Kelompok unit dihapus.');
    }
}
