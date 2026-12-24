<?php

namespace App\Http\Requests;

use App\Enums\DigitalServiceCategory;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class DigitalServiceRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true; // Otorisasi lewat policy di controller.
    }

    public function rules(): array
    {
        return [
            'category' => ['required', Rule::in(array_column(DigitalServiceCategory::cases(), 'value'))],
            'name' => ['required', 'string', 'max:100'],
            'operators' => ['nullable', 'string', 'max:255'],
            'description' => ['nullable', 'string', 'max:2000'],
            'price_note' => ['nullable', 'string', 'max:100'],
            'is_active' => ['required', 'boolean'],
            'is_available' => ['required', 'boolean'],
            'is_popular' => ['required', 'boolean'],
            'urutan' => ['required', 'integer', 'min:0', 'max:999'],
        ];
    }

    public function attributes(): array
    {
        return [
            'category' => 'kategori',
            'name' => 'nama layanan',
            'operators' => 'operator/penyedia',
            'description' => 'deskripsi',
            'price_note' => 'catatan biaya',
            'is_active' => 'status tampil',
            'is_available' => 'status ketersediaan',
            'is_popular' => 'tanda populer',
            'urutan' => 'urutan',
        ];
    }
}
