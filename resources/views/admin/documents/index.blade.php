@extends('layouts.admin')

@section('title', 'Dokumen')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Dokumen</h1>
            <p class="mt-1 text-sm text-ink-500">Legalitas &amp; laporan. Dokumen tampil publik hanya bila ditandai "publik".</p>
        </div>
        <a href="{{ route('admin.documents.create') }}" class="btn-primary"><i data-lucide="plus" class="h-4 w-4"></i> Unggah Dokumen</a>
    </div>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Dokumen</th>
                    <th class="px-4 py-3">Jenis</th>
                    <th class="px-4 py-3">Publik</th>
                    <th class="px-4 py-3">Terbit</th>
                    <th class="px-4 py-3 text-right">Aksi</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($documents as $document)
                    <tr class="hover:bg-clay-50">
                        <td class="max-w-sm px-4 py-3">
                            <p class="truncate font-semibold">{{ $document->title }}</p>
                        </td>
                        <td class="px-4 py-3">{{ $document->type ?? '—' }}</td>
                        <td class="px-4 py-3"><span class="{{ $document->is_public ? 'badge-success' : 'badge-neutral' }}">{{ $document->is_public ? 'Publik' : 'Privat' }}</span></td>
                        <td class="px-4 py-3 text-xs">{{ $document->published_at ? indonesian_date($document->published_at) : '—' }}</td>
                        <td class="px-4 py-3">
                            <div class="flex justify-end gap-2">
                                <a href="{{ route('documents.download', $document) }}" class="btn-ghost btn-sm" title="Unduh"><i data-lucide="download" class="h-4 w-4"></i></a>
                                <a href="{{ route('admin.documents.edit', $document) }}" class="btn-ghost btn-sm" title="Edit"><i data-lucide="pencil" class="h-4 w-4"></i></a>
                                <form method="POST" action="{{ route('admin.documents.destroy', $document) }}" onsubmit="return confirm('Hapus dokumen ini?')">
                                    @csrf @method('DELETE')
                                    <button type="submit" class="btn-ghost btn-sm text-red-700" title="Hapus"><i data-lucide="trash-2" class="h-4 w-4"></i></button>
                                </form>
                            </div>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="5" class="px-4 py-8 text-center text-ink-500">Belum ada dokumen.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $documents->links() }}</div>
@endsection
