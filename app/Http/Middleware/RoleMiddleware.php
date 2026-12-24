<?php

namespace App\Http\Middleware;

use App\Enums\Role;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Middleware role: batasi route admin per role.
 * Penggunaan: ->middleware('role:admin,director').
 */
class RoleMiddleware
{
    public function handle(Request $request, Closure $next, string ...$roles): Response
    {
        $user = $request->user();

        if (! $user || ! $user->is_active) {
            abort(403);
        }

        $allowed = array_map(
            fn (string $role) => Role::tryFrom($role),
            $roles,
        );

        $allowed = array_filter($allowed, fn (?Role $role) => $role !== null);

        if ($allowed === [] && ! in_array($user->role, [Role::Admin, Role::Editor, Role::Director], true)) {
            abort(403);
        }

        if ($allowed !== [] && ! in_array($user->role, $allowed, true)) {
            abort(403);
        }

        return $next($request);
    }
}
