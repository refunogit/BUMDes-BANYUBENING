<?php

namespace App\Enums;

/**
 * Kategori layanan digital/loket BUMDes (promosi publik, informatif):
 * listrik PLN & token, PDAM & air bersih, pulsa & paket data, top up
 * e-wallet, top up game, internet & TV kabel, BPJS, pajak PBB & iuran, dll.
 *
 * - label()/icon()/iconClass(): tampilan kartu (ikon + warna otomatis).
 * - filterGroup(): kelompok chip filter katalog loket
 *   (Semua · Listrik & Air · E-Wallet & Pulsa · Internet & TV · BPJS & Pajak).
 */
enum DigitalServiceCategory: string
{
    case TokenListrik = 'token_listrik';
    case PdamAir = 'pdam_air';
    case PulsaData = 'pulsa_data';
    case Ewallet = 'ewallet';
    case Game = 'game';
    case InternetTv = 'internet_tv';
    case Bpjs = 'bpjs';
    case PajakPbb = 'pajak_pbb';
    case Lainnya = 'lainnya';

    public function label(): string
    {
        return match ($this) {
            self::TokenListrik => 'Listrik PLN & Token',
            self::PdamAir => 'PDAM & Air Bersih',
            self::PulsaData => 'Pulsa & Paket Data',
            self::Ewallet => 'Top Up E-Wallet',
            self::Game => 'Top Up Game',
            self::InternetTv => 'Internet & TV Kabel',
            self::Bpjs => 'BPJS & Asuransi',
            self::PajakPbb => 'Pajak PBB & Iuran',
            self::Lainnya => 'Layanan Digital Lainnya',
        };
    }

    /** Nama ikon lucide untuk kartu katalog. */
    public function icon(): string
    {
        return match ($this) {
            self::TokenListrik => 'zap',
            self::PdamAir => 'droplets',
            self::PulsaData => 'smartphone',
            self::Ewallet => 'wallet',
            self::Game => 'gamepad-2',
            self::InternetTv => 'wifi',
            self::Bpjs => 'heart-pulse',
            self::PajakPbb => 'file-text',
            self::Lainnya => 'sparkles',
        };
    }

    /** Kelas warna ikon (lingkaran) — kontras WCAG AA pada putih & dark. */
    public function iconClass(): string
    {
        return match ($this) {
            self::TokenListrik => 'bg-amber-100 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300',
            self::PdamAir => 'bg-cyan-100 text-cyan-700 dark:bg-cyan-500/15 dark:text-cyan-300',
            self::PulsaData => 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
            self::Ewallet => 'bg-sky-100 text-sky-700 dark:bg-sky-500/15 dark:text-sky-300',
            self::Game => 'bg-violet-100 text-violet-700 dark:bg-violet-500/15 dark:text-violet-300',
            self::InternetTv => 'bg-indigo-100 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300',
            self::Bpjs => 'bg-rose-100 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300',
            self::PajakPbb => 'bg-orange-100 text-orange-700 dark:bg-orange-500/15 dark:text-orange-300',
            self::Lainnya => 'bg-teal-100 text-teal-700 dark:bg-teal-500/15 dark:text-teal-300',
        };
    }

    /** Kelompok chip filter pada katalog loket. */
    public function filterGroup(): string
    {
        return match ($this) {
            self::TokenListrik, self::PdamAir => 'listrik_air',
            self::PulsaData, self::Ewallet, self::Game => 'ewallet_pulsa',
            self::InternetTv => 'internet_tv',
            self::Bpjs, self::PajakPbb => 'bpjs_pajak',
            self::Lainnya => 'lainnya',
        };
    }

    /** Chip filter tampilan (urutan tetap; chip tanpa anggota disembunyikan). */
    public static function filterChips(): array
    {
        return [
            'listrik_air' => 'Listrik & Air',
            'ewallet_pulsa' => 'E-Wallet & Pulsa',
            'internet_tv' => 'Internet & TV',
            'bpjs_pajak' => 'BPJS & Pajak',
            'lainnya' => 'Lainnya',
        ];
    }

    /** Opsi dropdown di panel admin. */
    public static function options(): array
    {
        return array_map(
            fn (self $case) => ['value' => $case->value, 'label' => $case->label()],
            self::cases()
        );
    }
}
