<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Support\HtmlSanitizer;
use App\Http\Requests\ProductRequest;
use App\Models\AuditLog;
use App\Models\Product;
use App\Models\Unit;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class ProductController extends Controller
{
    public function index(Request $request): View
    {
        $products = Product::query()
            ->with('unit:id,name,slug')
            ->when($request->filled('q'), fn ($q) => $q->where('name', 'like', '%'.$request->string('q').'%'))
            ->when($request->filled('unit'), fn ($q) => $q->where('unit_id', $request->integer('unit')))
            ->when($request->filled('status'), fn ($q) => $q->where('status', $request->string('status')))
            ->orderBy('sort_order')
            ->orderBy('name')
            ->paginate(15)
            ->withQueryString();

        return view('admin.products.index', [
            'products' => $products,
            'units' => Unit::query()->orderBy('name')->get(['id', 'name']),
            'statuses' => \App\Enums\ProductStatus::cases(),
        ]);
    }

    public function create(Request $request): View
    {
        return view('admin.products.form', [
            'product' => new Product(['status' => \App\Enums\ProductStatus::Tersedia->value, 'price' => 0]),
            'units' => Unit::query()->where('is_active', true)->orderBy('name')->get(),
            'preselectedUnit' => (int) $request->query('unit', 0),
        ]);
    }

    public function store(ProductRequest $request): RedirectResponse
    {
        $product = Product::query()->create($this->prepare($request));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'product.created',
            'subject_type' => 'product',
            'subject_id' => $product->id,
            'description' => 'Membuat produk: '.$product->name,
        ]);

        return redirect()->route('admin.products.index')->with('status', 'Produk berhasil dibuat.');
    }

    public function edit(Product $product): View
    {
        return view('admin.products.form', [
            'product' => $product,
            'units' => Unit::query()->where('is_active', true)->orderBy('name')->get(),
            'preselectedUnit' => 0,
        ]);
    }

    public function update(ProductRequest $request, Product $product): RedirectResponse
    {
        $product->update($this->prepare($request, $product));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'product.updated',
            'subject_type' => 'product',
            'subject_id' => $product->id,
            'description' => 'Memperbarui produk: '.$product->name,
        ]);

        return redirect()->route('admin.products.index')->with('status', 'Produk berhasil diperbarui.');
    }

    public function destroy(Request $request, Product $product): RedirectResponse
    {
        FileUpload::delete($product->image);
        $product->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'product.deleted',
            'subject_type' => 'product',
            'subject_id' => $product->id,
            'description' => 'Menghapus produk: '.$product->name,
        ]);

        return redirect()->route('admin.products.index')->with('status', 'Produk dihapus.');
    }

    private function prepare(ProductRequest $request, ?Product $product = null): array
    {
        $data = $request->safe()->except(['image']);
        $data['description'] = HtmlSanitizer::clean($data['description'] ?? null);

        if ($request->hasFile('image')) {
            $data['image'] = FileUpload::image($request->file('image'), 'products', $product?->image);
        }

        return $data;
    }
}
