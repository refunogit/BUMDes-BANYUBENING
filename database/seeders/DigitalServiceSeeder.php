<?php

namespace Database\Seeders;

use App\Enums\DigitalServiceCategory;
use App\Models\DigitalService;
use Illuminate\Database\Seeder;

/**
 * Data awal layanan digital harian (PROMOSI, bersifat informasi).
 * Semua catatan biaya memakai teks generik tanpa angka karangan —
 * nominal resmi ditentukan pengurus lewat panel admin (Layanan Digital).
 */
class DigitalServiceSeeder extends Seeder
{
    public function run(): void
    {
        $items = [
            [
                'category' => DigitalServiceCategory::PulsaData->value,
                'name' => 'Pulsa All Operator',
                'operators' => 'Telkomsel, Indosat, XL Axiata, Tri, Smartfren, by.U',
                'description' => 'Isi ulang pulsa seluruh operator, nominal mulai kecil. Diproses langsung saat Anda menunggu.',
            ],
            [
                'category' => DigitalServiceCategory::PulsaData->value,
                'name' => 'Paket Data All Operator',
                'operators' => 'Telkomsel, Indosat, XL Axiata, Tri, Smartfren, by.U',
                'description' => 'Paket internet harian, mingguan, dan bulanan sesuai kebutuhan.',
            ],
            [
                'category' => DigitalServiceCategory::TokenListrik->value,
                'name' => 'Token Listrik PLN Prabayar',
                'operators' => 'PLN',
                'description' => 'Beli token listrik untuk meteran prabayar — struk resmi langsung diberikan.',
            ],
            [
                'category' => DigitalServiceCategory::Ewallet->value,
                'name' => 'Top Up E-Wallet',
                'operators' => 'DANA, GoPay, OVO, GrabPay, ShopeePay',
                'description' => 'Isi saldo dompet digital favorit Anda untuk belanja dan transportasi online.',
            ],
            [
                'category' => DigitalServiceCategory::Bpjs->value,
                'name' => 'Pembayaran BPJS Kesehatan',
                'operators' => 'BPJS Kesehatan',
                'description' => 'Bayar iuran BPJS Kesehatan kelas I, II, dan III tanpa harus ke kantor cabang.',
            ],
            [
                'category' => DigitalServiceCategory::InternetTv->value,
                'name' => 'Pembayaran Internet & TV Kabel',
                'operators' => 'TODO: KONFIRMASI BUMDes',
                'description' => 'Lunasi tagihan internet rumah dan TV kabel berlangganan di tempat.',
            ],
            [
                'category' => DigitalServiceCategory::Game->value,
                'name' => 'Top Up Game',
                'operators' => 'Mobile Legends, Free Fire, PUBG Mobile, Genshin Impact, dll',
                'description' => 'Top up diamond, UC, dan skin game favorit — cocok untuk anak muda desa.',
            ],
            [
                'category' => DigitalServiceCategory::Lainnya->value,
                'name' => 'Layanan Digital Lainnya',
                'operators' => null,
                'description' => 'Kebutuhan digital lainnya? Tanyakan langsung ke petugas kios BUMDes.',
            ],
        ];

        foreach ($items as $index => $item) {
            DigitalService::query()->updateOrCreate(
                ['category' => $item['category'], 'name' => $item['name']],
                $item + ['is_active' => true, 'urutan' => ($index + 1) * 10, 'price_note' => 'Biaya admin menyesuaikan — TODO: KONFIRMASI BUMDes']
            );
        }
    }
}
