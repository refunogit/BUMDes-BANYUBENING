<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Support\HtmlSanitizer;
use App\Http\Requests\GalleryAlbumRequest;
use App\Models\AuditLog;
use App\Models\GalleryAlbum;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class GalleryAlbumController extends Controller
{
    public function index(Request $request): View
    {
        $albums = GalleryAlbum::query()
            ->withCount('photos')
            ->when($request->filled('q'), fn ($q) => $q->where('title', 'like', '%'.$request->string('q').'%'))
            ->orderBy('sort_order')
            ->paginate(12)
            ->withQueryString();

        return view('admin.gallery.index', ['albums' => $albums]);
    }

    public function create(): View
    {
        return view('admin.gallery.form', ['album' => new GalleryAlbum(['is_active' => true])]);
    }

    public function store(GalleryAlbumRequest $request): RedirectResponse
    {
        $album = GalleryAlbum::query()->create($this->prepare($request));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'gallery_album.created',
            'subject_type' => 'gallery_album',
            'subject_id' => $album->id,
            'description' => 'Membuat album: '.$album->title,
        ]);

        return redirect()->route('admin.gallery.edit-photos', $album)->with('status', 'Album berhasil dibuat. Silakan unggah foto.');
    }

    public function edit(GalleryAlbum $album): View
    {
        return view('admin.gallery.form', ['album' => $album]);
    }

    public function update(GalleryAlbumRequest $request, GalleryAlbum $album): RedirectResponse
    {
        $album->update($this->prepare($request, $album));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'gallery_album.updated',
            'subject_type' => 'gallery_album',
            'subject_id' => $album->id,
            'description' => 'Memperbarui album: '.$album->title,
        ]);

        return redirect()->route('admin.gallery.index')->with('status', 'Album berhasil diperbarui.');
    }

    public function destroy(Request $request, GalleryAlbum $album): RedirectResponse
    {
        foreach ($album->photos as $photo) {
            FileUpload::delete($photo->image);
        }
        FileUpload::delete($album->cover_image);
        $album->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'gallery_album.deleted',
            'subject_type' => 'gallery_album',
            'subject_id' => $album->id,
            'description' => 'Menghapus album: '.$album->title,
        ]);

        return redirect()->route('admin.gallery.index')->with('status', 'Album dihapus.');
    }

    private function prepare(GalleryAlbumRequest $request, ?GalleryAlbum $album = null): array
    {
        $data = $request->safe()->except(['cover_image']);
        $data['description'] = HtmlSanitizer::clean($data['description'] ?? null);

        if ($request->hasFile('cover_image')) {
            $data['cover_image'] = FileUpload::image($request->file('cover_image'), 'gallery/covers', $album?->cover_image);
        }

        return $data;
    }
}
