<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\AuditLog;
use App\Models\GalleryAlbum;
use App\Models\GalleryPhoto;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;

/**
 * Kelola foto di dalam album (unggah banyak sekaligus, urutkan, hapus).
 */
class GalleryPhotoController extends Controller
{
    public function show(Request $request, GalleryAlbum $album): View
    {
        return view('admin.gallery.photos', [
            'album' => $album->load(['photos' => fn ($q) => $q->orderBy('sort_order')]),
        ]);
    }

    public function store(Request $request, GalleryAlbum $album): RedirectResponse
    {
        $request->validate([
            'images' => ['required', 'array', 'max:20'],
            'images.*' => ['required', 'image', 'mimes:jpg,jpeg,png,webp', 'max:'.(int) config('security.upload_max_kb', 2048)],
            'captions' => ['nullable', 'array'],
            'captions.*' => ['nullable', 'string', 'max:150'],
        ], [
            'images.max' => 'Maksimal 20 foto per unggahan.',
            'images.*.max' => 'Ukuran foto maksimal 2 MB.',
        ]);

        $images = $request->file('images');
        $captions = (array) $request->input('captions', []);
        $nextOrder = ((int) $album->photos()->max('sort_order')) + 1;

        foreach ($images as $index => $image) {
            $album->photos()->create([
                'caption' => $captions[$index] ?? null,
                'image' => FileUpload::image($image, 'gallery/photos'),
                'sort_order' => $nextOrder++,
            ]);
        }

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'gallery_photo.uploaded',
            'subject_type' => 'gallery_album',
            'subject_id' => $album->id,
            'description' => 'Mengunggah '.count($images).' foto ke album: '.$album->title,
        ]);

        return redirect()->route('admin.gallery.edit-photos', $album)->with('status', 'Foto berhasil diunggah.');
    }

    public function update(Request $request, GalleryPhoto $photo): RedirectResponse
    {
        $validated = $request->validate([
            'caption' => ['nullable', 'string', 'max:150'],
            'sort_order' => ['nullable', 'integer', 'min:0', 'max:999'],
        ]);

        $photo->update($validated);

        return redirect()->route('admin.gallery.edit-photos', $photo->album)->with('status', 'Foto diperbarui.');
    }

    public function destroy(Request $request, GalleryPhoto $photo): RedirectResponse
    {
        $album = $photo->album;
        FileUpload::delete($photo->image);
        $photo->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'gallery_photo.deleted',
            'subject_type' => 'gallery_photo',
            'subject_id' => $photo->id,
            'description' => 'Menghapus foto dari album: '.$album->title,
        ]);

        return redirect()->route('admin.gallery.edit-photos', $album)->with('status', 'Foto dihapus.');
    }
}
