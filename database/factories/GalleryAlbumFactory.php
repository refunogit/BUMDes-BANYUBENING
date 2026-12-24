<?php

namespace Database\Factories;

use App\Models\GalleryAlbum;
use App\Models\GalleryPhoto;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

class GalleryAlbumFactory extends Factory
{
    public function definition(): array
    {
        $title = fake()->unique()->randomElement([
            'Peresmian Kantor BUMDes', 'Panen Raya Padi Organik',
            'Pelatihan Wirausaha Muda', 'Pameran Produk Desa',
        ]);

        return [
            'title' => $title,
            'slug' => Str::slug($title.'-'.fake()->unique()->numberBetween(1, 999)),
            'description' => fake()->sentence(12),
            'is_active' => true,
            'sort_order' => fake()->numberBetween(0, 10),
        ];
    }

    public function withPhotos(int $count = 4): static
    {
        return $this->has(GalleryPhoto::factory()->count($count), 'photos');
    }
}
