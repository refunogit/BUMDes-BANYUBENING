<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class ElectricityBillRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        $bill = $this->route('bill');

        return [
            'electricity_customer_id' => ['required', 'exists:electricity_customers,id'],
            'period' => ['required', 'date_format:Y-m'],
            'usage_kwh' => ['required', 'integer', 'min:0', 'max:100000'],
            // Nominal rupiah 0 - 100 juta.
            'base_amount' => ['required', 'integer', 'min:0', 'max:100000000'],
            'admin_bank_fee' => ['nullable', 'integer', 'min:0', 'max:1000000'],
            'service_fee' => ['nullable', 'integer', 'min:0', 'max:1000000'],
            'fine_amount' => ['nullable', 'integer', 'min:0', 'max:10000000'],
        ];
    }
}
