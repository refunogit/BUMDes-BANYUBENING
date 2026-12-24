<?php

namespace Database\Factories;

use Illuminate\Database\Eloquent\Factories\Factory;

class SettingFactory extends Factory
{
    public function definition(): array
    {
        return [
            'group' => 'general',
            'key' => fake()->unique()->slug(2),
            'value' => fake()->sentence(3),
            'label' => fake()->words(2, true),
            'type' => 'text',
            'is_public' => true,
        ];
    }
}
