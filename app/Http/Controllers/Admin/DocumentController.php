<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Http\Requests\DocumentRequest;
use App\Models\AuditLog;
use App\Models\Document;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class DocumentController extends Controller
{
    public function index(Request $request): View
    {
        $documents = Document::query()
            ->when($request->filled('q'), fn ($q) => $q->where('title', 'like', '%'.$request->string('q').'%'))
            ->latest('published_at')
            ->paginate(12)
            ->withQueryString();

        return view('admin.documents.index', ['documents' => $documents]);
    }

    public function create(): View
    {
        return view('admin.documents.form', ['document' => new Document(['is_public' => false])]);
    }

    public function store(DocumentRequest $request): RedirectResponse
    {
        $document = Document::query()->create($this->prepare($request));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'document.created',
            'subject_type' => 'document',
            'subject_id' => $document->id,
            'description' => 'Mengunggah dokumen: '.$document->title,
        ]);

        return redirect()->route('admin.documents.index')->with('status', 'Dokumen berhasil diunggah.');
    }

    public function edit(Document $document): View
    {
        return view('admin.documents.form', ['document' => $document]);
    }

    public function update(DocumentRequest $request, Document $document): RedirectResponse
    {
        $document->update($this->prepare($request, $document));

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'document.updated',
            'subject_type' => 'document',
            'subject_id' => $document->id,
            'description' => 'Memperbarui dokumen: '.$document->title,
        ]);

        return redirect()->route('admin.documents.index')->with('status', 'Dokumen berhasil diperbarui.');
    }

    public function destroy(Request $request, Document $document): RedirectResponse
    {
        FileUpload::delete($document->file);
        $document->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'document.deleted',
            'subject_type' => 'document',
            'subject_id' => $document->id,
            'description' => 'Menghapus dokumen: '.$document->title,
        ]);

        return redirect()->route('admin.documents.index')->with('status', 'Dokumen dihapus.');
    }

    private function prepare(DocumentRequest $request, ?Document $document = null): array
    {
        $data = $request->safe()->except(['file']);

        if ($request->hasFile('file')) {
            $data['file'] = FileUpload::document($request->file('file'), 'documents', $document?->file);
        }

        return $data;
    }
}
