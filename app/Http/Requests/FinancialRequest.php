<?php

namespace App\Http\Requests;

use App\Enums\FinancialReportType;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

/** Validasi baris laporan keuangan & catatan (semua diisi Super Admin). */
class FinancialRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'period' => ['required', 'date_format:Y-m'],
            'report_type' => ['required', Rule::enum(FinancialReportType::class)],
            'item_group' => ['nullable', 'string', 'max:40'],
            'label' => ['required', 'string', 'min:2', 'max:150'],
            'amount' => ['nullable', 'integer', 'min:-9999999999', 'max:9999999999'],
            'is_total' => ['nullable', 'boolean'],
            'urutan' => ['nullable', 'integer', 'min:0', 'max:999'],
        ];
    }
}
