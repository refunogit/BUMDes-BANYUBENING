<?php

use App\Models\Setting;

if (! function_exists('rupiah')) {
    /** Format angka menjadi Rupiah, mis. "Rp 1.250.000". */
    function rupiah(?float $value, bool $withSymbol = true): string
    {
        $formatted = number_format((float) ($value ?? 0), 0, ',', '.');

        return ($withSymbol ? 'Rp ' : '').$formatted;
    }
}

if (! function_exists('setting')) {
    /** Ambil satu nilai pengaturan berdasarkan key. */
    function setting(string $key, ?string $default = null): ?string
    {
        return Setting::get($key) ?? $default;
    }
}

if (! function_exists('period_label')) {
    /** Ubah "2026-03" menjadi "Maret 2026" atau "2026" tetap "2026". */
    function period_label(string $period): string
    {
        if (str_contains($period, '-')) {
            $months = [
                1 => 'Januari', 2 => 'Februari', 3 => 'Maret', 4 => 'April',
                5 => 'Mei', 6 => 'Juni', 7 => 'Juli', 8 => 'Agustus',
                9 => 'September', 10 => 'Oktober', 11 => 'November', 12 => 'Desember',
            ];
            [$year, $month] = array_pad(explode('-', $period), 2, '');

            return trim(($months[(int) $month] ?? '').' '.$year);
        }

        return $period;
    }
}

if (! function_exists('indonesian_date')) {
    /** Tanggal berbahasa Indonesia, mis. "24 Desember 2026". */
    function indonesian_date(?Carbon\CarbonInterface $date, bool $withTime = false): string
    {
        if (! $date) {
            return '';
        }

        $months = [
            1 => 'Januari', 2 => 'Februari', 3 => 'Maret', 4 => 'April',
            5 => 'Mei', 6 => 'Juni', 7 => 'Juli', 8 => 'Agustus',
            9 => 'September', 10 => 'Oktober', 11 => 'November', 12 => 'Desember',
        ];

        $result = $date->day.' '.$months[$date->month].' '.$date->year;
        if ($withTime) {
            $result .= ' '.sprintf('%02d:%02d', $date->hour, $date->minute);
        }

        return $result;
    }
}
