<?php

namespace App\Http\Requests;

use App\Enums\Role;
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

        $passwordRule = $this->isMethod('POST')
            ? ['required', 'string', 'min:10', 'max:64', 'regex:/^\S.*\S$/']
            : ['nullable', 'string', 'min:10', 'max:64', 'regex:/^\S.*\S$/'];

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
            'role' => ['required', Rule::enum(Role::class)],
            'is_active' => ['nullable', 'boolean'],
            'password' => $passwordRule,
        ];
    }

    public function messages(): array
    {
        return [
            'password.min' => 'Password minimal 10 karakter.',
            'password.regex' => 'Password tidak boleh diawali/diakhiri spasi.',
        ];
    }
}
