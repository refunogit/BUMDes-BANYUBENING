<?php

namespace App\Http\Controllers;

use App\Models\Unit;
use App\Models\UnitCategory;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * Daftar kelompok unit usaha & unit usaha beserta katalog produk.
 * Identitas unit belum dikonfirmasi => data seeder bertanda TODO.
 */
class UnitController extends Controller
{
    public function index(Request $request): View
    {
        $categories = UnitCategory::query()
            ->where('is_active', true)
            ->orderBy('sort_order')
            ->with(['units' => fn ($q) => $q->where('is_active', true)->orderBy('sort_order')])
            ->get();

        return view('units.index', ['categories' => $categories]);
    }

    public function show(Request $request, Unit $unit): View
    {
        abort_unless($unit->is_active, 404);

        // Eager load 'unit' mencegah N+1 pada kartu produk (memori & query hemat).
        $products = $unit->products()
            ->whereIn('status', [\App\Enums\ProductStatus::Tersedia->value, \App\Enums\ProductStatus::Habis->value])
            ->with('unit:id,name,slug')
            ->orderBy('sort_order')
            ->get();

        $related = Unit::query()
            ->where('is_active', true)
            ->where('unit_category_id', $unit->unit_category_id)
            ->where('id', '!=', $unit->id)
            ->limit(3)
            ->get();

        return view('units.show', ['unit' => $unit, 'products' => $products, 'related' => $related]);
    }
}
