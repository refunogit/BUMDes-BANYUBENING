<?php

namespace App\Http\Controllers;

use App\Models\DigitalService;
use App\Models\Faq;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * Halaman "Layanan & FAQ": alur layanan & syarat (sewa peralatan desa,
 * PAMSIMAS, kemitraan UMKM) dengan smooth accordion.
 */
class ServiceController extends Controller
{
    public function index(Request $request): View
    {
        return view('layanan.index', [
            'faqs' => Faq::query()->orderBy('urutan')->orderBy('id')->get(),
            // Promosi layanan digital harian (pulsa, token listrik, e-wallet, dll).
            'digitalServices' => DigitalService::query()->active()->available()->ordered()->get(),
        ]);
    }
}
