<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class VillageStatisticRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'label' => ['required', 'string', 'min:3', 'max:100'],
            'nilai' => ['required', 'integer', 'min:0', 'max:9999999'],
            'urutan' => ['nullable', 'integer', 'min:0', 'max:999'],
        ];
    }
}
