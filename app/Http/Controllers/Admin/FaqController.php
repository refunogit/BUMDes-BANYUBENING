<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Support\HtmlSanitizer;
use App\Http\Requests\FaqRequest;
use App\Models\AuditLog;
use App\Models\Faq;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class FaqController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', Faq::class);

        return view('admin.faqs.index', [
            'faqs' => Faq::query()->orderBy('urutan')->orderBy('id')->get(),
        ]);
    }

    public function store(FaqRequest $request): RedirectResponse
    {
        $this->authorize('create', Faq::class);

        $validated = $request->validated();
        $validated['jawaban'] = HtmlSanitizer::clean($validated['jawaban'] ?? null);

        $faq = Faq::query()->create($validated);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'faq.created',
            'subject_type' => 'faq',
            'subject_id' => $faq->id,
            'description' => 'Menambah FAQ: '.$faq->pertanyaan,
        ]);

        return redirect()->route('admin.faqs.index')->with('status', 'FAQ berhasil ditambahkan.');
    }

    public function update(FaqRequest $request, Faq $faq): RedirectResponse
    {
        $this->authorize('update', Faq::class);

        $validated = $request->validated();
        $validated['jawaban'] = HtmlSanitizer::clean($validated['jawaban'] ?? null);

        $faq->update($validated);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'faq.updated',
            'subject_type' => 'faq',
            'subject_id' => $faq->id,
            'description' => 'Memperbarui FAQ: '.$faq->pertanyaan,
        ]);

        return redirect()->route('admin.faqs.index')->with('status', 'FAQ berhasil diperbarui.');
    }

    public function destroy(Request $request, Faq $faq): RedirectResponse
    {
        $this->authorize('delete', Faq::class);

        $faq->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'faq.deleted',
            'subject_type' => 'faq',
            'subject_id' => null,
            'description' => 'Menghapus FAQ: '.$faq->pertanyaan,
        ]);

        return redirect()->route('admin.faqs.index')->with('status', 'FAQ dihapus.');
    }
}
