<?php

namespace App\Http\Middleware;

use App\Enums\Role;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Middleware role: batasi route admin per role.
 * Penggunaan: ->middleware('role:superadmin') atau tanpa parameter
 * (tanpa parameter = wajib salah satu role yang berwenang login).
 * Saat ini hanya ada satu peran: superadmin (keputusan pemilik produk).
 */
class RoleMiddleware
{
    public function handle(Request $request, Closure $next, string ...$roles): Response
    {
        $user = $request->user();

        if (! $user || ! $user->is_active) {
            abort(403);
        }

        $allowed = array_filter(
            array_map(fn (string $role) => Role::tryFrom($role), $roles),
            fn (?Role $role) => $role !== null,
        );

        if ($allowed === [] && ! $user->role instanceof Role) {
            abort(403);
        }

        if ($allowed !== [] && ! in_array($user->role, $allowed, true)) {
            abort(403);
        }

        return $next($request);
    }
}
