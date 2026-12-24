<?php

namespace App\Support;

/**
 * BSSN — Pemantauan Siklus Hidup PHP:
 * indikator versi PHP server masih didukung (active support / security fixes)
 * atau sudah End-of-Life. Data tanggal akhir dukungan keamanan dihardcode
 * (pembaruan via versi aplikasi), karena dashboard tidak boleh bergantung
 * pada layanan eksternal.
 */
class PhpLifecycle
{
    /** Tanggal akhir dukungan keamanan (security support) per cabang PHP. */
    public const SUPPORT_END = [
        '7.4' => '2022-11-28',
        '8.0' => '2023-11-26',
        '8.1' => '2025-12-31',
        '8.2' => '2026-12-31',
        '8.3' => '2027-12-31',
        '8.4' => '2028-12-31',
        '8.5' => '2029-12-31',
        '8.6' => '2030-12-31',
    ];

    public static function forCurrentVersion(): array
    {
        return self::forVersion(PHP_VERSION);
    }

    public static function forVersion(string $version): array
    {
        $family = implode('.', array_slice(explode('.', $version), 0, 2));
        $end = self::SUPPORT_END[$family] ?? null;

        $status = 'unknown';
        $daysLeft = null;

        if ($end !== null) {
            $endAt = \Carbon\Carbon::parse($end)->endOfDay();
            $daysLeft = (int) now()->diffInDays($endAt, false);

            $status = match (true) {
                $daysLeft < 0 => 'eol',
                $daysLeft <= 90 => 'expiring',
                default => 'supported',
            };
        }

        return [
            'version' => $version,
            'family' => $family,
            'support_end' => $end,
            'days_left' => $daysLeft,
            'status' => $status,
            'recommended' => '8.3',
        ];
    }
}
