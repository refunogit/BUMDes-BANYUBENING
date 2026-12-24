@props([
    'action',
    'message' => 'Data dan foto terkait di server akan dihapus permanen. Lanjutkan?',
    'class' => 'btn-ghost btn-sm text-red-700',
    'label' => null,
])

{{-- Modal konfirmasi hapus: backdrop blur + panel scale-95 → scale-100 --}}
<form method="POST" action="{{ $action }}" x-data="{ open: false }" class="inline">
    @csrf @method('DELETE')

    <button type="button" @click="open = true" title="Hapus" class="{{ $class }}">
        @if ($label)
            {{ $label }}
        @else
            <i data-lucide="trash-2" class="h-4 w-4"></i>
        @endif
        @unless ($label) <span class="sr-only">Hapus</span> @endunless
    </button>

    <div x-show="open" x-cloak
         class="fixed inset-0 z-50 flex items-center justify-center p-4"
         @click.self="open = false" @keydown.escape.window="open = false"
         role="dialog" aria-modal="true" aria-labelledby="konfirmasi-hapus-judul">
        <div class="absolute inset-0 bg-slate-900/50 backdrop-blur-sm" aria-hidden="true"></div>
        <div class="card relative w-full max-w-md p-6 transition-all duration-200"
             :class="open ? 'scale-100 opacity-100' : 'scale-95 opacity-0'">
            <div class="flex items-start gap-4">
                <span class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-red-100 text-red-600">
                    <i data-lucide="alert-triangle" class="h-5 w-5" aria-hidden="true"></i>
                </span>
                <div>
                    <h3 id="konfirmasi-hapus-judul" class="font-heading font-bold">Konfirmasi Hapus</h3>
                    <p class="mt-1.5 text-sm text-ink-500">{{ $message }}</p>
                </div>
            </div>
            <div class="mt-6 flex justify-end gap-2">
                <button type="button" @click="open = false" class="btn-ghost">Batal</button>
                <button type="submit" class="btn-danger">
                    <i data-lucide="trash-2" class="h-4 w-4"></i> Hapus Permanen
                </button>
            </div>
        </div>
    </div>
</form>
