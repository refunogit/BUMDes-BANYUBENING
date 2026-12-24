<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class ElectricityCustomerRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        $customer = $this->route('customer');

        return [
            // ID pelanggan dibatasi aman (huruf/angka/-/) — anti injection saat lookup.
            'customer_code' => [
                'required', 'string', 'min:3', 'max:30', 'regex:/^[A-Za-z0-9\-\/\.]+$/',
                Rule::unique('electricity_customers', 'customer_code')->ignore($customer?->id),
            ],
            'name' => ['required', 'string', 'min:3', 'max:120'],
            'tariff' => ['nullable', 'string', 'max:40'],
            'is_active' => ['nullable', 'boolean'],
        ];
    }

    public function messages(): array
    {
        return [
            'customer_code.regex' => 'ID pelanggan hanya boleh huruf, angka, tanda hubung, garis miring, dan titik.',
        ];
    }
}
