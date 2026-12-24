<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Http\Requests\ElectricityCustomerRequest;
use App\Models\AuditLog;
use App\Models\ElectricityCustomer;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

/** CRUD pelanggan listrik desa (nama + ID pelanggan disimpan sekali). */
class ElectricityCustomerController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', ElectricityCustomer::class);

        $customers = ElectricityCustomer::query()
            ->withCount('bills')
            ->when($request->filled('q'), fn ($q) => $q->where('name', 'like', '%'.$request->string('q').'%')->orWhere('customer_code', 'like', '%'.$request->string('q').'%'))
            ->orderBy('name')
            ->paginate(15)
            ->withQueryString();

        return view('admin.electricity.customers', ['customers' => $customers]);
    }

    public function store(ElectricityCustomerRequest $request): RedirectResponse
    {
        $this->authorize('create', ElectricityCustomer::class);

        $customer = ElectricityCustomer::query()->create($request->validated());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'electricity-customer.created',
            'subject_type' => 'electricity_customer',
            'subject_id' => $customer->id,
            'description' => 'Menambah pelanggan listrik: '.$customer->name.' ('.$customer->customer_code.')',
        ]);

        return redirect()->route('admin.electricity-customers.index')->with('status', 'Pelanggan ditambahkan.');
    }

    public function update(ElectricityCustomerRequest $request, ElectricityCustomer $customer): RedirectResponse
    {
        $this->authorize('update', $customer);

        $customer->update($request->validated());

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'electricity-customer.updated',
            'subject_type' => 'electricity_customer',
            'subject_id' => $customer->id,
            'description' => 'Memperbarui pelanggan listrik: '.$customer->customer_code,
        ]);

        return redirect()->route('admin.electricity-customers.index')->with('status', 'Pelanggan diperbarui.');
    }

    public function destroy(Request $request, ElectricityCustomer $customer): RedirectResponse
    {
        $this->authorize('delete', $customer);

        $code = $customer->customer_code;
        $customer->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'electricity-customer.deleted',
            'subject_type' => 'electricity_customer',
            'subject_id' => null,
            'description' => 'Menghapus pelanggan listrik '.$code.' (beserta tagihannya).',
        ]);

        return redirect()->route('admin.electricity-customers.index')->with('status', 'Pelanggan dihapus.');
    }
}
