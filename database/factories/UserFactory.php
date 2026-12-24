<?php

namespace Database\Factories;

use App\Enums\Role;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Facades\Hash;

class UserFactory extends Factory
{
    protected static ?string $password = null;

    public function definition(): array
    {
        return [
            'name' => fake()->name(),
            'email' => fake()->unique()->safeEmail(),
            'username' => fake()->unique()->userName(),
            'email_verified_at' => now(),
            'password' => static::$password ??= Hash::make('password-123'),
            'role' => Role::SuperAdmin->value,
            'is_active' => true,
            // Testing/dev: anggap sandi sudah diganti agar alur "wajib ganti
            // sandi pertama login" tidak mengganggu suite (diuji terpisah).
            'password_changed_at' => now(),
        ];
    }

    public function admin(): static
    {
        return $this->state(fn () => ['role' => Role::SuperAdmin->value]);
    }

    /** Sandi bawaan belum diganti -> terkena middleware password.changed. */
    public function mustChangePassword(): static
    {
        return $this->state(fn () => ['password_changed_at' => null]);
    }

    public function inactive(): static
    {
        return $this->state(fn () => ['is_active' => false]);
    }
}
