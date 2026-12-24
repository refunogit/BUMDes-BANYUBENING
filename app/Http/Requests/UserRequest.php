<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class UserRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        $user = $this->route('user');

        // Kebijakan kata sandi kuat: min 8 karakter, wajib huruf besar +
        // huruf kecil + angka (Password::min(8)->mixedCase()->numbers()).
        $passwordRule = [
            'max:64',
            \Illuminate\Validation\Rules\Password::min(8)->mixedCase()->numbers(),
        ];
        $passwordRule[] = $this->isMethod('POST') ? 'required' : 'nullable';

        return [
            'name' => ['required', 'string', 'min:3', 'max:120'],
            'username' => [
                'nullable', 'string', 'min:3', 'max:40', 'alpha_dash',
                Rule::unique('users', 'username')->ignore($user?->id),
            ],
            'email' => [
                'required', 'email:rfc', 'max:150',
                Rule::unique('users', 'email')->ignore($user?->id),
            ],
            // Peran tunggal superadmin diset langsung di controller (bukan dari form).
            'is_active' => ['nullable', 'boolean'],
            'password' => $passwordRule,
        ];
    }

    public function messages(): array
    {
        return [
            'password.min' => 'Password minimal 8 karakter.',
            'password.mixedCase' => 'Password harus mengandung huruf besar dan huruf kecil.',
            'password.numbers' => 'Password harus mengandung angka.',
        ];
    }
}
