<?php

namespace App\Http\Controllers;

use App\Models\GalleryAlbum;
use Illuminate\Http\Request;
use Illuminate\View\View;

class GalleryController extends Controller
{
    public function index(Request $request): View
    {
        $albums = GalleryAlbum::query()
            ->where('is_active', true)
            ->orderBy('sort_order')
            ->with('photos')
            ->paginate(9);

        return view('gallery.index', ['albums' => $albums]);
    }

    public function show(Request $request, GalleryAlbum $album): View
    {
        abort_unless($album->is_active, 404);

        return view('gallery.show', [
            'album' => $album->load(['photos' => fn ($q) => $q->orderBy('sort_order')]),
        ]);
    }
}
