<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Http\Requests\ElectricityBillRequest;
use App\Models\AuditLog;
use App\Models\ElectricityBill;
use App\Models\ElectricityCustomer;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * CRUD tagihan listrik bulanan. Nilai admin bank & biaya layanan otomatis
 * terisi dari Pengaturan (default) — Super Admin cukup mengubah bila beda.
 * Reset bulanan tersedia manual (tombol) + otomatis via schedule.
 */
class ElectricityBillController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', ElectricityBill::class);

        $period = $request->input('period', now()->format('Y-m'));
        if (! preg_match('/^\d{4}-\d{2}$/', (string) $period)) {
            $period = now()->format('Y-m');
        }

        $bills = ElectricityBill::query()
            ->with('customer:id,customer_code,name,tariff')
            ->where('period', $period)
            ->orderBy(ElectricityBill::query()->getModel()->qualifyColumn('id'))
            ->get()
            ->sortBy(fn ($bill) => $bill->customer?->name ?? '')
            ->values();

        return view('admin.electricity.bills', [
            'bills' => $bills,
            'customers' => ElectricityCustomer::query()->where('is_active', true)->orderBy('name')->get(),
            'period' => $period,
            'periods' => ElectricityBill::query()->select('period')->distinct()->orderByDesc('period')->pluck('period'),
            'defaults' => [
                'admin_bank' => (int) (\App\Models\Setting::get('electricity_admin_bank_default', '2500') ?: 0),
                'service_fee' => (int) (\App\Models\Setting::get('electricity_service_fee_default', '0') ?: 0),
            ],
        ]);
    }

    public function store(ElectricityBillRequest $request): RedirectResponse
    {
        $this->authorize('create', ElectricityBill::class);

        $data = $request->validated();
        // Satu tagihan per pelanggan per periode (idempotent saat diinput ulang).
        $bill = ElectricityBill::query()->updateOrCreate(
            [
                'electricity_customer_id' => $data['electricity_customer_id'],
                'period' => $data['period'],
            ],
            collect($data)->only('usage_kwh', 'base_amount', 'admin_bank_fee', 'service_fee', 'fine_amount')->all(),
        );

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'electricity-bill.created',
            'subject_type' => 'electricity_bill',
            'subject_id' => $bill->id,
            'description' => 'Menyimpan tagihan listrik '.$bill->period.' untuk '.($bill->customer?->customer_code ?? $data['electricity_customer_id']),
        ]);

        return redirect()->route('admin.electricity-bills.index', ['period' => $bill->period])
            ->with('status', 'Tagihan tersimpan (otomatis menimpa bila sudah ada).');
    }

    public function update(ElectricityBillRequest $request, ElectricityBill $bill): RedirectResponse
    {
        $this->authorize('update', $bill);

        $bill->update(collect($request->validated())->only('usage_kwh', 'base_amount', 'admin_bank_fee', 'service_fee', 'fine_amount')->all());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'electricity-bill.updated',
            'subject_type' => 'electricity_bill',
            'subject_id' => $bill->id,
            'description' => 'Memperbarui tagihan listrik '.$bill->period.' ('.($bill->customer?->customer_code ?? '-').')',
        ]);

        return redirect()->route('admin.electricity-bills.index', ['period' => $bill->period])
            ->with('status', 'Tagihan diperbarui.');
    }

    public function destroy(Request $request, ElectricityBill $bill): RedirectResponse
    {
        $this->authorize('delete', $bill);

        $period = $bill->period;
        $bill->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'electricity-bill.deleted',
            'subject_type' => 'electricity_bill',
            'subject_id' => null,
            'description' => 'Menghapus tagihan listrik '.$period.'.',
        ]);

        return redirect()->route('admin.electricity-bills.index', ['period' => $period])
            ->with('status', 'Tagihan dihapus.');
    }

    /** Form konfirmasi reset (hapus tagihan) satu/semua periode. */
    public function resetForm(Request $request): View
    {
        $this->authorize('delete', ElectricityBill::class);

        return view('admin.electricity.reset', [
            'periods' => ElectricityBill::query()->select('period')->distinct()->orderByDesc('period')->pluck('period'),
        ]);
    }

    /** Reset manual: hapus tagihan satu periode (pelanggan TETAP tersimpan). */
    public function reset(Request $request): RedirectResponse
    {
        $this->authorize('delete', ElectricityBill::class);

        $period = $request->input('period');
        if (! is_string($period) || ! preg_match('/^\d{4}-\d{2}$/', $period)) {
            return back()->withErrors('Periode tidak valid.');
        }

        $count = ElectricityBill::query()->where('period', $period)->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'electricity-bill.reset',
            'subject_type' => 'electricity_bill',
            'subject_id' => null,
            'description' => "Reset tagihan listrik periode {$period} ({$count} baris dihapus; data pelanggan tetap).",
        ]);

        return redirect()->route('admin.electricity-bills.index', ['period' => now()->format('Y-m')])
            ->with('status', "Reset periode {$period} selesai — {$count} tagihan dihapus. Data pelanggan tetap tersimpan.");
    }
}
