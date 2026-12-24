<?php

namespace App\Http\Requests;

use App\Enums\StatisticPeriod;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class StatisticRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'unit_id' => ['required', 'exists:units,id'],
            'period_type' => ['required', Rule::enum(StatisticPeriod::class)],
            'period' => [
                'required',
                'string',
                'regex:/^\d{4}(-\d{2})?$/',
                function (string $attribute, mixed $value, \Closure $fail) {
                    // Bulanan: bulan harus 01-12. Tahunan: tanpa akhiran.
                    if (str_contains((string) $value, '-')) {
                        $month = (int) mb_substr((string) $value, 5, 2);
                        if ($month < 1 || $month > 12) {
                            $fail('Bulan pada periode harus 01 sampai 12.');
                        }
                    }
                },
            ],
            'omzet' => ['required', 'numeric', 'min:0', 'max:999999999999999.99'],
            'revenue' => ['required', 'numeric', 'min:0', 'max:999999999999999.99'],
            'profit' => ['nullable', 'numeric', 'min:0', 'max:999999999999999.99'],
            'notes' => ['nullable', 'string', 'max:1000'],
        ];
    }

    public function messages(): array
    {
        return [
            'period.regex' => 'Format periode harus YYYY untuk tahunan atau YYYY-MM untuk bulanan.',
            'omzet.required' => 'Omzet wajib diisi (boleh 0).',
            'revenue.required' => 'Pendapatan wajib diisi (boleh 0).',
        ];
    }
}
