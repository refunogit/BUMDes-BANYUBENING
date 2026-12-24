<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Support\HtmlSanitizer;
use App\Http\Requests\StaffRequest;
use App\Models\AuditLog;
use App\Models\Staff;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class StaffController extends Controller
{
    public function index(Request $request): View
    {
        $staff = Staff::query()
            ->when($request->filled('q'), fn ($q) => $q->where('name', 'like', '%'.$request->string('q').'%'))
            ->orderBy('sort_order')
            ->paginate(15)
            ->withQueryString();

        return view('admin.staff.index', ['staff' => $staff]);
    }

    public function create(): View
    {
        return view('admin.staff.form', ['staff' => new Staff(['is_active' => true])]);
    }

    public function store(StaffRequest $request): RedirectResponse
    {
        $staff = Staff::query()->create($this->prepare($request));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'staff.created',
            'subject_type' => 'staff',
            'subject_id' => $staff->id,
            'description' => 'Menambah pengurus: '.$staff->name,
        ]);

        return redirect()->route('admin.staff.index')->with('status', 'Pengurus berhasil ditambahkan.');
    }

    public function edit(Staff $staff): View
    {
        return view('admin.staff.form', ['staff' => $staff]);
    }

    public function update(StaffRequest $request, Staff $staff): RedirectResponse
    {
        $staff->update($this->prepare($request, $staff));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'staff.updated',
            'subject_type' => 'staff',
            'subject_id' => $staff->id,
            'description' => 'Memperbarui pengurus: '.$staff->name,
        ]);

        return redirect()->route('admin.staff.index')->with('status', 'Pengurus berhasil diperbarui.');
    }

    public function destroy(Request $request, Staff $staff): RedirectResponse
    {
        FileUpload::delete($staff->photo);
        $staff->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'staff.deleted',
            'subject_type' => 'staff',
            'subject_id' => $staff->id,
            'description' => 'Menghapus pengurus: '.$staff->name,
        ]);

        return redirect()->route('admin.staff.index')->with('status', 'Pengurus dihapus.');
    }

    private function prepare(StaffRequest $request, ?Staff $staff = null): array
    {
        $data = $request->safe()->except(['photo']);
        $data['bio'] = HtmlSanitizer::clean($data['bio'] ?? null);

        if ($request->hasFile('photo')) {
            $data['photo'] = FileUpload::image($request->file('photo'), 'staff', $staff?->photo);
        }

        return $data;
    }
}
