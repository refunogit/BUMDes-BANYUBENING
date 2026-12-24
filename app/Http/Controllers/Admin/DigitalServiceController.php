<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Support\HtmlSanitizer;
use App\Http\Requests\DigitalServiceRequest;
use App\Models\AuditLog;
use App\Models\DigitalService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class DigitalServiceController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', DigitalService::class);

        return view('admin.digital-services.index', [
            'services' => DigitalService::query()->orderBy('urutan')->orderBy('id')->get(),
            'categories' => \App\Enums\DigitalServiceCategory::options(),
        ]);
    }

    public function store(DigitalServiceRequest $request): RedirectResponse
    {
        $this->authorize('create', DigitalService::class);

        $validated = $request->validated();
        $validated['description'] = HtmlSanitizer::clean($validated['description'] ?? null);

        $service = DigitalService::query()->create($validated);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'digital_service.created',
            'subject_type' => 'digital_service',
            'subject_id' => $service->id,
            'description' => 'Menambah layanan digital: '.$service->name,
        ]);

        return redirect()->route('admin.digital-services.index')->with('status', 'Layanan digital berhasil ditambahkan.');
    }

    public function update(DigitalServiceRequest $request, DigitalService $digitalService): RedirectResponse
    {
        $this->authorize('update', DigitalService::class);

        $validated = $request->validated();
        $validated['description'] = HtmlSanitizer::clean($validated['description'] ?? null);

        $digitalService->update($validated);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'digital_service.updated',
            'subject_type' => 'digital_service',
            'subject_id' => $digitalService->id,
            'description' => 'Mengubah layanan digital: '.$digitalService->name,
        ]);

        return redirect()->route('admin.digital-services.index#digital-service-'.$digitalService->id)
            ->with('status', 'Layanan digital berhasil diperbarui.');
    }

    public function destroy(Request $request, DigitalService $digitalService): RedirectResponse
    {
        $this->authorize('delete', DigitalService::class);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'digital_service.deleted',
            'subject_type' => 'digital_service',
            'subject_id' => $digitalService->id,
            'description' => 'Menghapus layanan digital: '.$digitalService->name,
        ]);

        $digitalService->delete();

        return redirect()->route('admin.digital-services.index')->with('status', 'Layanan digital berhasil dihapus.');
    }
}
