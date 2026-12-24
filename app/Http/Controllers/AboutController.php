<?php

namespace App\Http\Controllers;

use App\Models\Staff;
use App\Models\Setting;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\View\View;

/**
 * Halaman "Tentang": profil, visi misi, sambutan, pengurus (Staff),
 * legalitas & dokumen resmi. Semua identitas dari Settings; bila belum
 * dikonfirmasi, view menampilkan placeholder TODO: KONFIRMASI BUMDes.
 */
class AboutController extends Controller
{
    public function index(Request $request): View
    {
        $settings = Cache::remember('about.settings', now()->addMinutes(15), function () {
            return Setting::all()->mapWithKeys(fn ($s) => [$s->key => $s->value]);
        });

        $staff = Staff::query()->where('is_active', true)->orderBy('sort_order')->get();

        return view('about', ['settings' => $settings, 'staff' => $staff]);
    }

    /** Unduh dokumen publik (legalitas/laporan). Non-publik diblokir. */
    public function downloadDocument(int $document): \Symfony\Component\HttpFoundation\Response
    {
        $documentModel = \App\Models\Document::query()->public()->findOrFail($document);

        abort_unless(\Illuminate\Support\Facades\Storage::disk('public')->exists($documentModel->file), 404);

        return \Illuminate\Support\Facades\Storage::disk('public')->response($documentModel->file, \Illuminate\Support\Str::slug($documentModel->title).'.pdf');
    }
}
