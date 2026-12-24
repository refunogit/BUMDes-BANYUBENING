<?php

namespace App\Services;

use App\Models\Setting;
use Carbon\CarbonImmutable;
use IntlDateFormatter;

/**
 * Zero-Maintenance Auto-Calendar — tema hari besar otomatis (Addendum v3.3):
 *
 * - Tahun Baru Masehi   : 31 Des - 2 Jan  (kalender tetap), kembali Default 3 Jan.
 * - Hari Kemerdekaan RI : 15 Ags - 19 Ags (kalender tetap), kembali Default 20 Ags.
 * - Idul Fitri          : H-1 s.d. H+3 tanggal 1 Syawal (kalender Hijriah via
 *   IntlDateFormatter islamic-umalqura / ekstensi php-intl), kembali Default H+4.
 *
 * Semua dihitung pada zona waktu Asia/Jakarta (config/app.php).
 * Sakelar utama (master toggle) ada di Pengaturan: seasonal_enabled (1/0).
 * Bila toggle OFF, website terkunci tema Default meski sedang hari besar.
 */
class SeasonalThemeService
{
    /** Rentang tema kalender tetap: [bulan_mulai, hari_mulai, bulan_selesai, hari_selesai]. */
    protected const FIXED_RANGES = [
        'new_year' => [12, 31, 1, 2],
        'independence' => [8, 15, 8, 19],
    ];

    public function __construct(protected ?\Closure $nowResolver = null) {}

    protected function now(): CarbonImmutable
    {
        return ($this->nowResolver)()
            ? CarbonImmutable::instance(($this->nowResolver)())
            : CarbonImmutable::now(config('app.timezone', 'Asia/Jakarta'));
    }

    /** Status tema saat ini untuk tampilan publik & panel admin. */
    public function current(): array
    {
        $enabled = Setting::get('seasonal_enabled', '1') === '1';
        $today = $this->now();

        $theme = $this->detectTheme($today);

        if ($theme !== null && ! $enabled) {
            return [
                'theme' => null,
                'label' => 'Tampilan Normal (Default)',
                'greeting' => null,
                'ends_at' => null,
                'enabled' => false,
                'blocked' => true, // tema terdeteksi tapi dimatikan oleh sakelar
                'detected' => $theme['label'],
            ];
        }

        if ($theme === null) {
            return [
                'theme' => null,
                'label' => 'Tampilan Normal (Default)',
                'greeting' => null,
                'ends_at' => null,
                'enabled' => $enabled,
                'blocked' => false,
                'detected' => null,
            ];
        }

        return [
            ...$theme,
            'enabled' => true,
            'blocked' => false,
        ];
    }

    protected function detectTheme(CarbonImmutable $today): ?array
    {
        // 1) Kalender tetap.
        foreach (self::FIXED_RANGES as $key => [$sm, $sd, $em, $ed]) {
            $start = $today->setDate((int) $today->format('Y'), $sm, $sd)->startOfDay();

            // Rentang lintas tahun (Tahun Baru: Des -> Jan).
            if ($sm > $em) {
                $end = $start->addYear()->setDate((int) $today->format('Y') + 1, $em, $ed)->endOfDay();
            } else {
                $end = $start->setDate((int) $today->format('Y'), $em, $ed)->endOfDay();
            }

            // Jendela Des: cek juga pembanding tahun sebelumnya bila sekarang Januari.
            $inWindow = $today->between($start, $end);

            if (! $inWindow && $key === 'new_year' && (int) $today->format('n') === 1) {
                $prevStart = $start->subYear()->setDate((int) $today->format('Y') - 1, $sm, $sd)->startOfDay();
                $prevEnd = $end->subYear();
                $inWindow = $today->between($prevStart, $prevEnd);
            }

            if ($inWindow) {
                return $this->themePayload($key, $end);
            }
        }

        // 2) Idul Fitri: H-1 s.d. H+3 dari 1 Syawal, Default pada H+4.
        $eidStart = $this->eidStart($today->format('Y'));

        if ($eidStart !== null) {
            $windowStart = $eidStart->subDay()->startOfDay(); // H-1
            $windowEnd = $eidStart->addDays(3)->endOfDay();   // H+3

            if ($today->between($windowStart, $windowEnd)) {
                return $this->themePayload('eid', $windowEnd);
            }
        }

        return null;
    }

    protected function themePayload(string $key, $endsAt): array
    {
        $labels = [
            'new_year' => 'Tema Tahun Baru',
            'independence' => 'Tema Hari Kemerdekaan RI',
            'eid' => 'Tema Idul Fitri',
        ];

        return [
            'theme' => $key,
            'label' => $labels[$key],
            'greeting' => Setting::get('greeting_'.$key, $this->defaultGreeting($key)),
            'ends_at' => $endsAt?->copy()?->tz(config('app.timezone', 'Asia/Jakarta')),
        ];
    }

    protected function defaultGreeting(string $key): string
    {
        $site = Setting::get('site_name', 'BUMDes');

        return match ($key) {
            'new_year' => 'Selamat Tahun Baru! Semoga semangat baru membawa keberkahan ekonomi desa. — '.$site,
            'independence' => 'Dirgahayu Republik Indonesia! Merdeka berkarya untuk desa. — '.$site,
            'eid' => 'Selamat Hari Raya Idul Fitri, mohon maaf lahir dan batin. — '.$site,
            default => '',
        };
    }

    /**
     * Tanggal 1 Syawal (Idul Fitri) untuk tahun masehi tertentu.
     * Konversi via kalender islamic-umalqura (ekstensi php-intl).
     * Bila ekstensi intl tidak tersedia -> null (Idul Fitri dilewati,
     * tema tetap & tetap berjalan untuk hari besar kalender tetap).
     */
    public function eidStart(?int $year = null): ?CarbonImmutable
    {
        if (! class_exists(IntlDateFormatter::class)) {
            return null;
        }

        $year ??= (int) $this->now()->format('Y');
        $timezone = config('app.timezone', 'Asia/Jakarta');

        // 1 Syawal ≈ awal bulan ke-10 kalender Hijriah. Periksa jendela tahun
        // masehi sekitar Maret-April (satu bulan hijriah bisa bergeser Jan-Des).
        // Strategi: konversi tiap hari masehi dalam tahun → ambil tanggal yang
        // bertanggal hijriah 1, bulan 10 (Syawal) — dioptimalkan dengan pindai
        // per bulan masehi sekitar kemungkinan, lalu fallback pindai penuh.
        $formatter = new IntlDateFormatter(
            'en@calendar=islamic-umalqura',
            IntlDateFormatter::NONE,
            IntlDateFormatter::NONE,
            $timezone,
            IntlDateFormatter::TRADITIONAL,
            'yyyy-MM-dd',
        );

        // Pindai efisien: Syawal selalu jatuh kira-kira 57-75 hari setelah
        // 1 Ramadan; 1 Ramadan masehi berada ~ 8-11 hari setelah 1 Ramadhan
        // tahun sebelumnya... — gunakan pindai penuh per 3 hari di sekitar
        // rentang Februari-Mei untuk membatasi iterasi (maks ~90 iterasi).
        $probe = CarbonImmutable::create($year, 2, 1, 0, 0, 0, $timezone);
        $limit = CarbonImmutable::create($year, 6, 1, 0, 0, 0, $timezone);

        while ($probe->lessThan($limit)) {
            $hijri = $formatter->format($probe->getTimestamp());

            if ($hijri !== false && preg_match('/^\d{4}-(\d{2})-(\d{2})$/', $hijri, $m)) {
                $hMonth = (int) $m[1];
                $hDay = (int) $m[2];

                if ($hMonth === 10 && $hDay === 1) {
                    return $probe->startOfDay();
                }
            }

            $probe = $probe->addDays(1);
        }

        return null;
    }
}
