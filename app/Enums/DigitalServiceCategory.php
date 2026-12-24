<?php

namespace App\Enums;

/**
 * Kategori layanan digital harian (promosi publik):
 * pulsa & paket data, token listrik, top up e-wallet, BPJS,
 * internet/TV kabel, top up game, dan lainnya.
 *
 * Kategori mengikat ikon + warna kartu di tampilan publik
 * sehingga admin cukup memilih kategori tanpa mengatur desain.
 */
enum DigitalServiceCategory: string
{
    case PulsaData = 'pulsa_data';
    case TokenListrik = 'token_listrik';
    case Ewallet = 'ewallet';
    case Bpjs = 'bpjs';
    case InternetTv = 'internet_tv';
    case Game = 'game';
    case Lainnya = 'lainnya';

    public function label(): string
    {
        return match ($this) {
            self::PulsaData => 'Pulsa & Paket Data',
            self::TokenListrik => 'Token Listrik',
            self::Ewallet => 'Top Up E-Wallet',
            self::Bpjs => 'Pembayaran BPJS',
            self::InternetTv => 'Internet & TV Kabel',
            self::Game => 'Top Up Game',
            self::Lainnya => 'Layanan Digital Lainnya',
        };
    }

    /** Nama ikon lucide untuk kartu publik. */
    public function icon(): string
    {
        return match ($this) {
            self::PulsaData => 'smartphone',
            self::TokenListrik => 'zap',
            self::Ewallet => 'wallet',
            self::Bpjs => 'heart-pulse',
            self::InternetTv => 'wifi',
            self::Game => 'gamepad-2',
            self::Lainnya => 'sparkles',
        };
    }

    /** Kelas warna ikon (lingkaran) per kategori — kontras WCAG AA pada putih/dark. */
    public function iconClass(): string
    {
        return match ($this) {
            self::PulsaData => 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
            self::TokenListrik => 'bg-amber-100 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300',
            self::Ewallet => 'bg-sky-100 text-sky-700 dark:bg-sky-500/15 dark:text-sky-300',
            self::Bpjs => 'bg-rose-100 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300',
            self::InternetTv => 'bg-indigo-100 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300',
            self::Game => 'bg-violet-100 text-violet-700 dark:bg-violet-500/15 dark:text-violet-300',
            self::Lainnya => 'bg-teal-100 text-teal-700 dark:bg-teal-500/15 dark:text-teal-300',
        };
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
