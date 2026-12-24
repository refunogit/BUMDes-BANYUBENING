<?php

namespace App\Rules;

use Closure;
use Illuminate\Contracts\Validation\ValidationRule;

/**
 * Validasi rich text: menolak URL javascript: secara eksplisit.
 * Sanitasi penuh dilakukan oleh App\Support\HtmlSanitizer pada penyimpanan.
 */
class ValidRichText implements ValidationRule
{
    public function validate(string $attribute, mixed $value, Closure $fail): void
    {
        if (is_string($value) && str_contains($value, 'javascript:')) {
            $fail('Konten mengandung kode yang tidak diizinkan.');
        }
    }
}
