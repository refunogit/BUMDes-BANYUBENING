<?php

namespace App\Http\Controllers;

use App\Models\Document;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * Daftar dokumen publik (legalitas, laporan). Default is_public=false:
 * dokumen hanya tampil setelah admin menandainya publik.
 */
class DocumentController extends Controller
{
    public function index(Request $request): View
    {
        $documents = Document::query()
            ->public()
            ->whereNotNull('published_at')
            ->where('published_at', '<=', now())
            ->latest('published_at')
            ->paginate(10);

        return view('documents.index', ['documents' => $documents]);
    }
}
