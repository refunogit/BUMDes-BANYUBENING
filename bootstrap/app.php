<?php

use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
        then: function () {
            require __DIR__.'/../routes/admin.php';
        },
    )
    ->withMiddleware(function (Middleware $middleware) {
        $middleware->alias([
            'role' => \App\Http\Middleware\RoleMiddleware::class,
            'active' => \App\Http\Middleware\EnsureUserIsActive::class,
            'track-visit' => \App\Http\Middleware\TrackDailyVisit::class,
            'admin.ip' => \App\Http\Middleware\EnsureAdminIpAllowed::class,
            'password.changed' => \App\Http\Middleware\EnsurePasswordChanged::class,
        ]);

        // Profiling per-request (hanya aktif bila PROFILE_REQUESTS=true).
        $middleware->web(append: [\App\Http\Middleware\ProfileRequest::class]);
    })
    ->withExceptions(function (Exceptions $exceptions) {
        //
    })->create();
