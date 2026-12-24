<?php

namespace App\Http\Controllers\Admin;

use App\Enums\FinancialReportType;
use App\Http\Controllers\Controller;
use App\Http\Requests\FinancialNoteRequest;
use App\Http\Requests\FinancialRequest;
use App\Models\AuditLog;
use App\Models\FinancialNote;
use App\Models\FinancialReport;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * CRUD Laporan Keuangan (laba rugi, arus kas, neraca, perubahan modal,
 * catatan) per periode YYYY-MM. Unduh/etak (PDF via print) khusus Super Admin.
 */
class FinancialReportController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', FinancialReport::class);

        $period = $request->input('period');
        if (! is_string($period) || ! preg_match('/^\d{4}-\d{2}$/', $period)) {
            $period = FinancialReport::availablePeriods()[0] ?? now()->format('Y-m');
        }

        $rows = FinancialReport::query()
            ->where('period', $period)
            ->orderBy('report_type')
            ->orderBy('urutan')
            ->orderBy('id')
            ->get()
            ->groupBy('report_type');

        $notes = FinancialNote::query()->where('period', $period)->orderBy('urutan')->orderBy('id')->get();

        return view('admin.finance.index', [
            'period' => $period,
            'periods' => FinancialReport::availablePeriods(),
            'reportTypes' => FinancialReportType::cases(),
            'rows' => $rows,
            'notes' => $notes,
        ]);
    }

    public function store(FinancialRequest $request): RedirectResponse
    {
        $this->authorize('create', FinancialReport::class);

        $row = FinancialReport::query()->create($request->validated());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'finance.created',
            'subject_type' => 'financial_report',
            'subject_id' => $row->id,
            'description' => 'Menambah baris laporan keuangan '.$row->period.': '.$row->label,
        ]);

        return back()->with('status', 'Baris laporan tersimpan.');
    }

    public function update(FinancialRequest $request, FinancialReport $report): RedirectResponse
    {
        $this->authorize('update', $report);

        $report->update(collect($request->validated())->only('period', 'report_type', 'item_group', 'label', 'amount', 'is_total', 'urutan')->all());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'finance.updated',
            'subject_type' => 'financial_report',
            'subject_id' => $report->id,
            'description' => 'Memperbarui baris laporan keuangan: '.$report->label,
        ]);

        return back()->with('status', 'Baris laporan diperbarui.');
    }

    public function destroy(Request $request, FinancialReport $report): RedirectResponse
    {
        $this->authorize('delete', $report);

        $label = $report->label;
        $report->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'finance.deleted',
            'subject_type' => 'financial_report',
            'subject_id' => null,
            'description' => 'Menghapus baris laporan keuangan: '.$label,
        ]);

        return back()->with('status', 'Baris laporan dihapus.');
    }

    // ===== Catatan atas laporan keuangan =====

    public function storeNote(FinancialNoteRequest $request): RedirectResponse
    {
        $this->authorize('create', FinancialReport::class);

        $note = FinancialNote::query()->create($request->validated());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'finance-note.created',
            'subject_type' => 'financial_note',
            'subject_id' => $note->id,
            'description' => 'Menambah catatan laporan: '.$note->title,
        ]);

        return back()->with('status', 'Catatan tersimpan.');
    }

    public function updateNote(FinancialNoteRequest $request, FinancialNote $note): RedirectResponse
    {
        $this->authorize('update', FinancialReport::class);

        $note->update(collect($request->validated())->only('period', 'title', 'description', 'urutan')->all());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'finance-note.updated',
            'subject_type' => 'financial_note',
            'subject_id' => $note->id,
            'description' => 'Memperbarui catatan laporan: '.$note->title,
        ]);

        return back()->with('status', 'Catatan diperbarui.');
    }

    public function destroyNote(Request $request, FinancialNote $note): RedirectResponse
    {
        $this->authorize('delete', FinancialReport::class);

        $title = $note->title;
        $note->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'finance-note.deleted',
            'subject_type' => 'financial_note',
            'subject_id' => null,
            'description' => 'Menghapus catatan laporan: '.$title,
        ]);

        return back()->with('status', 'Catatan dihapus.');
    }

    /** Unduh/etak laporan (PDF via dialog cetak browser) — Super Admin saja. */
    public function download(Request $request): View
    {
        $this->authorize('viewAny', FinancialReport::class);

        $period = $request->input('period');
        if (! is_string($period) || ! preg_match('/^\d{4}-\d{2}$/', $period)) {
            $period = FinancialReport::availablePeriods()[0] ?? now()->format('Y-m');
        }

        $rows = FinancialReport::query()
            ->where('period', $period)
            ->orderBy('report_type')->orderBy('urutan')->orderBy('id')
            ->get()
            ->groupBy('report_type');

        return view('admin.finance.print', [
            'period' => $period,
            'rows' => $rows,
            'notes' => FinancialNote::query()->where('period', $period)->orderBy('urutan')->get(),
            'siteName' => \App\Models\Setting::get('site_name', 'BUMDes'),
        ]);
    }
}
