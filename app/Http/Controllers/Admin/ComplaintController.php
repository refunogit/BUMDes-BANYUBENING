<?php

namespace App\Http\Controllers\Admin;

use App\Enums\ComplaintStatus;
use App\Http\Controllers\Controller;
use App\Models\AuditLog;
use App\Models\Complaint;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;
use Illuminate\View\View;

/**
 * Kotak masuk pengaduan: ubah status (Menunggu/Diproses/Selesai) &
 * tulis balasan resmi yang tampil di halaman pelacakan publik.
 */
class ComplaintController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', Complaint::class);

        $complaints = Complaint::query()
            ->when($request->filled('status'), fn ($q) => $q->where('status', $request->string('status')))
            ->when($request->filled('q'), fn ($q) => $q->where(fn ($qq) => $qq
                ->where('kode_tiket', 'like', '%'.$request->string('q').'%')
                ->orWhere('nama_pelapor', 'like', '%'.$request->string('q').'%')))
            ->latest()
            ->paginate(15)
            ->withQueryString();

        return view('admin.complaints.index', [
            'complaints' => $complaints,
            'statuses' => ComplaintStatus::cases(),
        ]);
    }

    public function show(Request $request, Complaint $complaint): View
    {
        $this->authorize('view', $complaint);

        return view('admin.complaints.show', [
            'complaint' => $complaint,
            'statuses' => ComplaintStatus::cases(),
        ]);
    }

    public function update(Request $request, Complaint $complaint): RedirectResponse
    {
        $this->authorize('update', $complaint);

        $validated = $request->validate([
            'status' => ['required', Rule::enum(ComplaintStatus::class)],
            'balasan_admin' => ['nullable', 'string', 'max:2000'],
        ], [
            'status.required' => 'Status wajib dipilih.',
        ]);

        $complaint->update($validated);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'complaint.updated',
            'subject_type' => 'complaint',
            'subject_id' => $complaint->id,
            'description' => 'Memperbarui pengaduan '.$complaint->kode_tiket.' → '.$complaint->status->label(),
        ]);

        return redirect()->route('admin.complaints.show', $complaint)->with('status', 'Status pengaduan diperbarui. Warga dapat melihat balasan di halaman pelacakan.');
    }

    public function destroy(Request $request, Complaint $complaint): RedirectResponse
    {
        $this->authorize('delete', $complaint);

        FileUpload::delete($complaint->lampiran_foto_path);
        $kode = $complaint->kode_tiket;
        $complaint->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'complaint.deleted',
            'subject_type' => 'complaint',
            'subject_id' => null,
            'description' => 'Menghapus pengaduan '.$kode.'.',
        ]);

        return redirect()->route('admin.complaints.index')->with('status', 'Pengaduan dihapus.');
    }
}
