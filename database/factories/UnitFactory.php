<?php

namespace Database\Factories;

use App\Models\UnitCategory;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

class UnitFactory extends Factory
{
    public function definition(): array
    {
        $name = fake()->unique()->randomElement([
            'Unit Simpan Pinjam', 'Unit Warung Desa', 'Unit Pertanian',
            'Unit Air Bersih', 'Unit Wisata Desa', 'Unit Produksi Keripik',
        ]);

        return [
            'unit_category_id' => UnitCategoryFactory::new(),
            'name' => $name,
            'slug' => Str::slug($name.'-'.fake()->unique()->numberBetween(1, 999)),
            'short_description' => fake()->sentence(8),
            'description' => fake()->paragraph(3),
            'is_active' => true,
            'sort_order' => fake()->numberBetween(0, 10),
        ];
    }
}
