<?php

namespace Database\Factories;

use Illuminate\Database\Eloquent\Factories\Factory;

class DocumentFactory extends Factory
{
    public function definition(): array
    {
        return [
            'title' => fake()->unique()->randomElement([
                'Laporan Keuangan Tahunan (Contoh Dev)', 'Badan Hukum BUMDes (Contoh Dev)',
                'AD/ART Terkini (Contoh Dev)', 'Laporan Kegiatan Triwulan (Contoh Dev)',
            ]),
            'description' => fake()->sentence(10),
            // Tanpa berkas asli; upload via panel admin.
            'file' => 'documents/placeholder-'.fake()->unique()->numberBetween(1, 9999).'.pdf',
            'type' => fake()->randomElement(['legalitas', 'laporan', 'kebijakan']),
            'published_at' => fake()->dateTimeBetween('-1 year', 'now'),
            'is_public' => false,
        ];
    }

    public function public(): static
    {
        return $this->state(fn () => ['is_public' => true]);
    }
}
