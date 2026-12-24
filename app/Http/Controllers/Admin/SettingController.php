<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\AuditLog;
use App\Models\Setting;
use App\Support\FileUpload;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\View\View;

/**
 * Pengaturan situs (identitas, kontak, tagline, dsb) - hanya Admin.
 * Key belum dikonfirmasi BUMDes tetap berisi placeholder TODO.
 */
class SettingController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', Setting::class);

        $settings = Setting::query()->orderBy('group')->orderBy('key')->get()->groupBy('group');

        return view('admin.settings.index', ['groups' => $settings]);
    }

    public function update(Request $request): RedirectResponse
    {
        $this->authorize('update', Setting::class);

        $settings = Setting::query()->get()->keyBy('key');

        foreach ($request->input('settings', []) as $key => $value) {
            $setting = $settings->get($key);
            if (! $setting) {
                continue;
            }

            // Field berkas (logo/hero) ditangani terpisah.
            if ($setting->type === 'image') {
                if ($request->hasFile("files.$key")) {
                    $request->validate([
                        "files.$key" => ['image', 'mimes:jpg,jpeg,png,webp,svg', 'max:'.(int) config('security.upload_max_kb', 2048)],
                    ]);
                    $path = FileUpload::image($request->file("files.$key"), 'settings', is_string($setting->value) ? $setting->value : null);
                    $setting->value = $path;
                }

                continue;
            }

            // Checkbox: nilai tidak dikirim berarti false.
            if ($setting->type === 'boolean') {
                $setting->value = (bool) $value;

                continue;
            }

            // Sakelar tema otomatis (toggle): checkbox bernilai 1/0.
            if ($setting->type === 'toggle') {
                $setting->value = $value === '1' || $value === 1 || $value === true ? '1' : '0';

                continue;
            }

            $setting->value = is_string($value) ? trim($value) : $value;
        }

        foreach ($settings as $setting) {
            $setting->save();
        }

        Cache::forget('home.page');
        Cache::forget('about.settings');

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'settings.updated',
            'subject_type' => 'setting',
            'subject_id' => null,
            'description' => 'Memperbarui pengaturan situs.',
        ]);

        return redirect()->route('admin.settings.index')->with('status', 'Pengaturan berhasil disimpan.');
    }
}
