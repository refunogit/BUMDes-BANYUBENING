<?php

namespace App\Http\Requests;

use App\Enums\ComplaintCategory;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

/**
 * Validasi pengaduan publik: honeypot anti-bot, lampiran gambar ketat
 * (jpg/jpeg/png/webp maks 2 MB), rate limit 3/10 menit di route middleware.
 */
class ComplaintRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    /** BSSN — Perlindungan formulir publik: bersihkan tag HTML (anti-XSS) sebelum validasi. */
    protected function prepareForValidation(): void
    {
        $clean = fn ($value) => is_string($value)
            ? trim(strip_tags(html_entity_decode($value, ENT_QUOTES, 'UTF-8')))
            : $value;

        $this->merge([
            'nama_pelapor' => $clean($this->input('nama_pelapor')),
            'kontak_pelapor' => $clean($this->input('kontak_pelapor')),
            'isi_aduan' => $clean($this->input('isi_aduan')),
        ]);
    }

    public function rules(): array
    {
        return [
            'nama_pelapor' => ['required', 'string', 'min:3', 'max:100'],
            'kontak_pelapor' => ['required', 'string', 'min:5', 'max:100'],
            'kategori_aduan' => ['required', Rule::enum(ComplaintCategory::class)],
            'isi_aduan' => ['required', 'string', 'min:20', 'max:2000'],
            'lampiran' => ['nullable', 'image', 'mimes:jpg,jpeg,png,webp', 'max:'.(int) config('security.upload_max_kb', 2048)],
            'website' => ['prohibited'], // honeypot anti-spam
        ];
    }

    public function messages(): array
    {
        return [
            'website.prohibited' => 'Formulir tidak valid.',
            'lampiran.mimes' => 'Lampiran hanya boleh JPG, JPEG, PNG, atau WebP.',
            'lampiran.max' => 'Ukuran lampiran maksimal 2 MB.',
        ];
    }
}
