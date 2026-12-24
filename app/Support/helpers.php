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

if (! function_exists('reading_minutes')) {
    /**
     * Estimasi waktu baca (menit) dari konten HTML, kecepatan ±200 kata/menit.
     * Ditampilkan sebagai "3 menit baca" pada kartu & detail informasi.
     */
    function reading_minutes(?string $html): int
    {
        $words = str_word_count(strip_tags(html_entity_decode((string) $html, ENT_QUOTES, 'UTF-8')));

        return max(1, (int) ceil($words / 200));
    }
}

if (! function_exists('wa_number')) {
    /**
     * Bersihkan nomor WhatsApp untuk link wa.me (08xx → 62xx).
     * Mengembalikan null bila belum diisi / masih placeholder TODO,
     * sehingga tombol WA hanya muncul setelah nomor resmi dikonfirmasi.
     */
    function wa_number(?string $raw): ?string
    {
        $raw = trim((string) $raw);
        if ($raw === '' || str_contains($raw, 'TODO')) {
            return null;
        }

        $digits = preg_replace('/\D/', '', $raw);

        if ($digits === null || strlen($digits) < 8) {
            return null;
        }

        if (str_starts_with($digits, '0')) {
            return '62'.substr($digits, 1);
        }

        return $digits;
    }
}
