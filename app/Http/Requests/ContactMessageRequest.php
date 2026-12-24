<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class ContactMessageRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'name' => ['required', 'string', 'min:3', 'max:100'],
            'email' => ['required', 'email:rfc', 'max:150'],
            'phone' => ['nullable', 'string', 'max:25', 'regex:/^[0-9+\-\s()]+$/'],
            'subject' => ['nullable', 'string', 'max:150'],
            'body' => ['required', 'string', 'min:20', 'max:2000'],
            'website' => ['prohibited'], // honeypot anti-spam
        ];
    }

    public function messages(): array
    {
        return [
            'website.prohibited' => 'Formulir tidak valid.',
        ];
    }
}
