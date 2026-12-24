<?php

namespace Database\Factories;

use App\Enums\StatisticPeriod;
use App\Enums\StatisticStatus;
use App\Models\BusinessStatistic;
use App\Models\Unit;
use Illuminate\Database\Eloquent\Factories\Factory;

class BusinessStatisticFactory extends Factory
{
    public function definition(): array
    {
        $year = fake()->numberBetween(now()->year - 1, now()->year);

        return [
            'unit_id' => UnitFactory::new(),
            'period_type' => StatisticPeriod::Monthly->value,
            'period' => $year.'-'.sprintf('%02d', fake()->numberBetween(1, 12)),
            'omzet' => fake()->randomFloat(2, 1_000_000, 50_000_000),
            'revenue' => fake()->randomFloat(2, 500_000, 20_000_000),
            'profit' => fake()->randomFloat(2, 100_000, 5_000_000),
            'status' => StatisticStatus::Draft->value,
            'version' => 1,
        ];
    }

    public function yearly(): static
    {
        return $this->state(fn (array $attrs) => [
            'period_type' => StatisticPeriod::Yearly->value,
            'period' => mb_substr((string) $attrs['period'], 0, 4),
        ]);
    }

    public function submitted(): static
    {
        return $this->state(fn () => ['status' => StatisticStatus::Submitted->value, 'submitted_at' => now()]);
    }

    public function approved(): static
    {
        return $this->state(fn () => [
            'status' => StatisticStatus::Approved->value,
            'submitted_at' => now()->subDays(3),
            'approved_at' => now(),
        ]);
    }
}
