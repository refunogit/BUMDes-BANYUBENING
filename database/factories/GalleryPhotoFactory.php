<?php

namespace Database\Factories;

use App\Models\GalleryAlbum;
use Illuminate\Database\Eloquent\Factories\Factory;

class GalleryPhotoFactory extends Factory
{
    public function definition(): array
    {
        return [
            'gallery_album_id' => GalleryAlbumFactory::new(),
            'caption' => fake()->sentence(6),
            // Tanpa file gambar asli (upload melalui panel admin).
            'image' => 'gallery/photos/placeholder-'.fake()->unique()->numberBetween(1, 9999).'.jpg',
            'sort_order' => fake()->numberBetween(0, 20),
        ];
    }
}
