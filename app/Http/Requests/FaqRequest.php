<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class FaqRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'pertanyaan' => ['required', 'string', 'min:5', 'max:200'],
            'jawaban' => ['required', 'string', 'min:5', 'max:2000'],
            'urutan' => ['nullable', 'integer', 'min:0', 'max:999'],
        ];
    }
}
