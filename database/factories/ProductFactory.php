<?php

namespace Database\Factories;

use App\Enums\ProductStatus;
use App\Models\Product;
use App\Models\Unit;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

class ProductFactory extends Factory
{
    public function definition(): array
    {
        $name = fake()->unique()->randomElement([
            'Beras Organik 5 kg', 'Keripik Singkong Pedas', 'Air isi ulang 19 L',
            'Pupuk Kompos 10 kg', 'Telur Ayam Kampung 1 kg', 'Tikar Pandan Motif Desa',
        ]);

        return [
            'unit_id' => UnitFactory::new(),
            'name' => $name,
            'slug' => Str::slug($name.'-'.fake()->unique()->numberBetween(1, 999)),
            'description' => fake()->paragraph(2),
            'price' => fake()->randomFloat(2, 5000, 250000),
            'price_note' => fake()->randomElement([null, 'per kg', 'per pcs', 'per liter']),
            'unit_measure' => fake()->randomElement(['kg', 'pcs', 'liter', null]),
            'status' => ProductStatus::Tersedia->value,
            'sort_order' => fake()->numberBetween(0, 10),
        ];
    }

    public function outOfStock(): static
    {
        return $this->state(fn () => ['status' => ProductStatus::Habis->value]);
    }

    public function hidden(): static
    {
        return $this->state(fn () => ['status' => ProductStatus::TidakAktif->value]);
    }
}
