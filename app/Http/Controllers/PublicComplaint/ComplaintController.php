<?php

namespace App\Http\Controllers;

use App\Enums\ComplaintCategory;
use App\Http\Requests\ComplaintRequest;
use App\Models\Complaint;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * Sistem Pengaduan & Aspirasi Masyarakat (fitur unggulan publik).
 * - Ticket otomatis BMD-2026-084, kartu sukses + tombol salin.
 * - Pelacakan status publik: Menunggu / Sedang Diproses / Selesai + balasan.
 * - Anti-spam: honeypot + throttle 3 pengiriman per 10 menit per IP.
 * - Privasi: halaman lacak tidak menampilkan nama/kontak/isi pelapor.
 */
class ComplaintController extends Controller
{
    public function create(Request $request): View
    {
        return view('complaints.create', [
            'categories' => ComplaintCategory::cases(),
            'ticket' => $request->session()->get('ticket'),
        ]);
    }

    public function store(ComplaintRequest $request): RedirectResponse
    {
        $data = $request->safe()->except(['website', 'lampiran']);

        $data['kode_tiket'] = Complaint::nextTicketCode();
        $data['status'] = 'menunggu';
        $data['ip_address'] = $request->ip();

        if ($request->hasFile('lampiran')) {
            $data['lampiran_foto_path'] = FileUpload::image($request->file('lampiran'), 'complaints');
        }

        Complaint::query()->create($data);

        return redirect()->route('complaints.create')->with('ticket', $data['kode_tiket']);
    }

    /** Lacak status berdasarkan kode tiket (GET, informasi terbatas). */
    public function track(Request $request): View
    {
        $code = strtoupper(trim((string) $request->query('kode', '')));

        $complaint = null;
        if ($code !== '') {
            $complaint = Complaint::query()->where('kode_tiket', $code)->first();
        }

        return view('complaints.track', [
            'code' => $code,
            'complaint' => $complaint,
        ]);
    }
}
