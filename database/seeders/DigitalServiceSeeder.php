<?php

namespace Database\Seeders;

use App\Enums\DigitalServiceCategory;
use App\Models\DigitalService;
use Illuminate\Database\Seeder;

/**
 * Data awal katalog layanan pembayaran di loket BUMDes (PROMOSI, informatif).
 *
 - Hanya layanan yang SUDAH ada di loket (is_available true). Layanan yang
   belum berjalan (mis. transfer & tarik tunai) TIDAK dimasukkan — begitu
   aktif, admin menambahkannya lewat panel (Layanan Digital) dan menandai
   "Tersedia di Loket".
 - Semua catatan biaya memakai placeholder generik tanpa angka karangan —
   nominal resmi ditentukan pengurus lewat panel admin.
 */
class DigitalServiceSeeder extends Seeder
{
    public function run(): void
    {
        // Nama lama dari seed sebelumnya yang tidak lagi dipakai (v3.3.2).
        $stale = [
            'Pulsa All Operator', 'Paket Data All Operator', 'Token Listrik PLN Prabayar',
            'Top Up E-Wallet', 'Pembayaran BPJS Kesehatan', 'Pembayaran Internet & TV Kabel',
            'Layanan Digital Lainnya', 'Transfer & Tarik Tunai',
        ];
        DigitalService::query()->whereIn('name', $stale)->delete();

        $items = [
            [
                'category' => DigitalServiceCategory::TokenListrik,
                'name' => 'Listrik PLN & Token',
                'operators' => 'Token PLN, ID pelanggan',
                'description' => 'Beli token & bayar tagihan listrik PLN.',
                'is_popular' => true,
            ],
            [
                'category' => DigitalServiceCategory::PulsaData,
                'name' => 'Pulsa & Paket Data',
                'operators' => 'Telkomsel, Indosat, XL, Tri, Smartfren, by.U',
                'description' => 'Isi pulsa & kuota internet semua operator.',
                'is_popular' => false,
            ],
            [
                'category' => DigitalServiceCategory::Ewallet,
                'name' => 'E-Wallet (DANA, OVO, GoPay)',
                'operators' => 'DANA, OVO, GoPay, ShopeePay, GrabPay',
                'description' => 'Isi saldo dompet digital favorit Anda.',
                'is_popular' => true,
            ],
            [
                'category' => DigitalServiceCategory::Game,
                'name' => 'Top Up Game',
                'operators' => 'Mobile Legends, Free Fire, PUBG Mobile, Genshin Impact',
                'description' => 'Isi diamond, UC & kebutuhan game favorit.',
                'is_popular' => false,
            ],
            [
                'category' => DigitalServiceCategory::InternetTv,
                'name' => 'Internet & WiFi (IndiHome/Lokal)',
                'operators' => 'IndiHome, internet lokal desa',
                'description' => 'Bayar tagihan internet & WiFi rumah/desa.',
                'is_popular' => false,
            ],
            [
                'category' => DigitalServiceCategory::InternetTv,
                'name' => 'TV Kabel & Hiburan',
                'operators' => 'Provider TV kabel desa — TODO: KONFIRMASI BUMDes',
                'description' => 'Bayar tagihan TV kabel & hiburan berlangganan.',
                'is_popular' => false,
            ],
            [
                'category' => DigitalServiceCategory::PdamAir,
                'name' => 'PDAM & Air Bersih',
                'operators' => 'Nomor pelanggan PDAM',
                'description' => 'Bayar tagihan air PDAM & air bersih desa.',
                'is_popular' => false,
            ],
            [
                'category' => DigitalServiceCategory::Bpjs,
                'name' => 'BPJS Kesehatan',
                'operators' => 'Nomor peserta BPJS',
                'description' => 'Bayar iuran BPJS Kesehatan bulanan.',
                'is_popular' => false,
            ],
            [
                'category' => DigitalServiceCategory::PajakPbb,
                'name' => 'Pajak PBB & Sampah',
                'operators' => 'NOP PBB',
                'description' => 'Pembayaran Pajak Bumi & Bangunan dan iuran sampah.',
                'is_popular' => false,
            ],
        ];

        foreach ($items as $index => $item) {
            DigitalService::query()->updateOrCreate(
                ['category' => $item['category']->value, 'name' => $item['name']],
                [
                    'category' => $item['category']->value,
                    'name' => $item['name'],
                    'operators' => $item['operators'],
                    'description' => $item['description'],
                    'is_popular' => $item['is_popular'],
                    'is_available' => true,
                    'is_active' => true,
                    'price_note' => 'Biaya admin menyesuaikan — TODO: KONFIRMASI BUMDes',
                    'urutan' => ($index + 1) * 10,
                ]
            );
        }
    }
}
