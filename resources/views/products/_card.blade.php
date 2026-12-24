<article class="card group flex flex-col overflow-hidden transition-shadow hover:shadow-md">
    @if ($product->image)
        <img src="{{ FileUpload::url($product->image) }}" alt="{{ $product->name }}" class="h-44 w-full object-cover transition-transform group-hover:scale-[1.02]">
    @else
        <div class="flex h-44 items-center justify-center bg-clay-100 dark:bg-slate-800 text-clay-300">
            <i data-lucide="package" class="h-10 w-10"></i>
        </div>
    @endif
    <div class="flex flex-1 flex-col p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-ocean-700">{{ $product->unit?->name }}</p>
        <h3 class="mt-1.5 font-bold leading-snug">
            <a href="{{ route('products.show', $product) }}" class="hover:text-forest-700 hover:underline underline-offset-2">{{ $product->name }}</a>
        </h3>
        <div class="prose-content mt-1 text-sm text-ink-500 dark:text-slate-400 line-clamp-2">{!! $product->description !!}</div>
        <div class="mt-auto flex items-center justify-between pt-4">
            <p class="text-lg font-extrabold text-forest-700">
                {{ rupiah($product->price) }}
                @if ($product->price_note)
                    <span class="text-xs font-medium text-ink-500 dark:text-slate-400">/ {{ $product->price_note }}</span>
                @endif
            </p>
            <span class="{{ $product->status === \App\Enums\ProductStatus::Tersedia->value ? 'badge-success' : 'badge-danger' }}">
                {{ $product->status->label() }}
            </span>
        </div>
    </div>
</article>
