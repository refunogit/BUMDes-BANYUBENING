<?php

namespace App\Http\Controllers;

use App\Models\Product;
use App\Models\Unit;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * Katalog produk publik: pencarian, filter unit, harga publik.
 * Bukan toko online: tidak ada keranjang/transaksi/tombol WhatsApp (PRD).
 */
class ProductController extends Controller
{
    public function index(Request $request): View
    {
        $validated = $request->validate([
            'q' => ['nullable', 'string', 'max:100'],
            'unit' => ['nullable', 'integer', 'exists:units,id'],
        ]);

        $products = Product::query()
            ->public()
            ->with('unit:id,name,slug')
            ->when($validated['q'] ?? null, fn ($q, $term) => $q->where(fn ($qq) => $qq
                ->where('name', 'like', '%'.$term.'%')
                ->orWhere('description', 'like', '%'.$term.'%')))
            ->when($validated['unit'] ?? null, fn ($q, $unitId) => $q->where('unit_id', $unitId))
            ->orderBy('sort_order')
            ->orderBy('name')
            ->paginate(12)
            ->withQueryString();

        return view('products.index', [
            'products' => $products,
            'units' => Unit::query()->where('is_active', true)->orderBy('name')->get(['id', 'name']),
            'search' => $validated['q'] ?? null,
            'selectedUnit' => (int) ($validated['unit'] ?? 0),
        ]);
    }

    public function show(Request $request, Product $product): View
    {
        // Tersedia & Habis tetap informatif di publik; Tidak Aktif disembunyikan.
        abort_unless($product->status->isPublic(), 404);

        $related = Product::query()
            ->public()
            ->where('unit_id', $product->unit_id)
            ->where('id', '!=', $product->id)
            ->limit(4)
            ->get();

        return view('products.show', ['product' => $product->load('unit'), 'related' => $related]);
    }
}
