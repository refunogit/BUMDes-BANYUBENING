@extends('layouts.admin')

@section('title', 'Pengurus')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Pengurus</h1>
            <p class="mt-1 text-sm text-ink-500">Nama pengurus &amp; foto diambil dari dokumen resmi BUMDes (TODO: KONFIRMASI BUMDes).</p>
        </div>
        <a href="{{ route('admin.staff.create') }}" class="btn-primary"><i data-lucide="plus" class="h-4 w-4"></i> Tambah Pengurus</a>
    </div>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Nama</th>
                    <th class="px-4 py-3">Jabatan</th>
                    <th class="px-4 py-3">Status</th>
                    <th class="px-4 py-3 text-right">Aksi</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($staff as $person)
                    <tr class="hover:bg-clay-50">
                        <td class="px-4 py-3">
                            <div class="flex items-center gap-3">
                                @if ($person->photo)
                                    <img src="{{ FileUpload::url($person->photo) }}" alt="" class="h-10 w-10 rounded-full object-cover">
                                @else
                                    <span class="flex h-10 w-10 items-center justify-center rounded-full bg-forest-50 text-forest-400"><i data-lucide="user-round" class="h-4 w-4"></i></span>
                                @endif
                                <p class="font-semibold">{{ $person->name }}</p>
                            </div>
                        </td>
                        <td class="px-4 py-3">{{ $person->position ?? '—' }}</td>
                        <td class="px-4 py-3"><span class="{{ $person->is_active ? 'badge-success' : 'badge-neutral' }}">{{ $person->is_active ? 'Aktif' : 'Nonaktif' }}</span></td>
                        <td class="px-4 py-3">
                            <div class="flex justify-end gap-2">
                                <a href="{{ route('admin.staff.edit', $person) }}" class="btn-ghost btn-sm" title="Edit"><i data-lucide="pencil" class="h-4 w-4"></i></a>
                                <form method="POST" action="{{ route('admin.staff.destroy', $person) }}" onsubmit="return confirm('Hapus pengurus ini?')">
                                    @csrf @method('DELETE')
                                    <button type="submit" class="btn-ghost btn-sm text-red-700" title="Hapus"><i data-lucide="trash-2" class="h-4 w-4"></i></button>
                                </form>
                            </div>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="4" class="px-4 py-8 text-center text-ink-500">Belum ada pengurus.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $staff->links() }}</div>
@endsection
