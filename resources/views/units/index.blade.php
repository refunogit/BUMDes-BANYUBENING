@extends('layouts.app')

@section('title', 'Unit Usaha')
@section('meta_description', 'Daftar kelompok unit usaha dan unit usaha ' . setting('site_name', 'BUMDes'))

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Unit Usaha</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Kelompok unit usaha yang dikelola BUMDes untuk menggerakkan ekonomi desa.</p>
        </div>
    </section>

    <div class="mx-auto max-w-7xl space-y-12 px-4 py-12 sm:px-6 lg:px-8">
        @forelse ($categories as $category)
            <section aria-labelledby="kategori-{{ $category->id }}">
                <div class="flex items-center gap-3">
                    <span class="flex h-11 w-11 items-center justify-center rounded-xl bg-forest-50 text-forest-700">
                        <i data-lucide="boxes" class="h-5 w-5" aria-hidden="true"></i>
                    </span>
                    <div>
                        <h2 id="kategori-{{ $category->id }}" class="text-xl font-bold">{{ $category->name }}</h2>
                        <p class="text-sm text-ink-500 dark:text-slate-400">{{ $category->description }}</p>
                    </div>
                </div>

                <div class="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                    @forelse ($category->units as $unit)
                        <a href="{{ route('units.show', $unit) }}" class="card group overflow-hidden transition-shadow hover:shadow-md">
                            @if ($unit->image)
                                <img src="{{ FileUpload::url($unit->image) }}" alt="{{ $unit->name }}" class="h-40 w-full object-cover transition-transform group-hover:scale-[1.02]">
                            @else
                                <div class="flex h-40 items-center justify-center bg-clay-100 dark:bg-slate-800 text-clay-300">
                                    <i data-lucide="store" class="h-10 w-10"></i>
                                </div>
                            @endif
                            <div class="p-5">
                                <h3 class="font-bold group-hover:text-forest-700">{{ $unit->name }}</h3>
                                <p class="mt-2 text-sm text-ink-500 dark:text-slate-400 line-clamp-2">{{ $unit->short_description }}</p>
                            </div>
                        </a>
                    @empty
                        <div class="col-span-full todo-placeholder sm:col-span-2 lg:col-span-3">
                            Belum ada unit usaha pada kelompok ini — <strong>TODO: KONFIRMASI BUMDes</strong>.
                        </div>
                    @endforelse
                </div>
            </section>
        @empty
            <div class="todo-placeholder">
                Kelompok unit usaha belum tersedia — <strong>TODO: KONFIRMASI BUMDes</strong> untuk daftar unit resmi.
            </div>
        @endforelse
    </div>
@endsection
