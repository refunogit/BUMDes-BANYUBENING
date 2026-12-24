<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class DocumentRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        $requiredFile = $this->isMethod('POST') ? ['required'] : ['nullable'];

        return [
            'title' => ['required', 'string', 'min:3', 'max:150'],
            'description' => ['nullable', 'string', 'max:1000'],
            'file' => [...$requiredFile, 'file', 'mimes:pdf', 'max:'.(int) config('security.upload_max_kb', 2048)],
            'type' => ['nullable', 'string', 'max:50'],
            'published_at' => ['nullable', 'date'],
            'is_public' => ['nullable', 'boolean'],
        ];
    }
}
