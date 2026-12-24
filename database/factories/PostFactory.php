<?php

namespace Database\Factories;

use App\Enums\PostCategory;
use App\Enums\PostStatus;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

class PostFactory extends Factory
{
    public function definition(): array
    {
        $title = fake()->unique()->randomElement([
            'Gotong Royong Pembersihan Jalur Desa Berhasil Digelar',
            'Pelatihan Digital Marketing untuk Pemuda BUMDes',
            'Pengumuman Jadwal Penyaluran Bantuan UMKM',
            'Kunjungan Mitra Usaha dari Kabupaten Sebelah',
            'Musyawarah Desa Rencana Unit Usaha Baru',
        ]);

        return [
            'category' => fake()->randomElement([PostCategory::Activity->value, PostCategory::News->value, PostCategory::Announcement->value]),
            'title' => $title,
            'slug' => Str::slug($title.'-'.fake()->unique()->numberBetween(1, 999)),
            'excerpt' => fake()->sentence(15),
            'body' => '<p>'.fake()->paragraph(4).'</p>',
            'status' => PostStatus::Published->value,
            'published_at' => fake()->dateTimeBetween('-1 year', 'now'),
            'author_id' => UserFactory::new(),
        ];
    }

    public function draft(): static
    {
        return $this->state(fn () => ['status' => PostStatus::Draft->value, 'published_at' => null]);
    }
}
