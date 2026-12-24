<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * BSSN — Pembatasan IP Opsional (IP Whitelisting):
 * bila config security.admin_ip_whitelist tidak kosong, akses ke portal
 * admin (login + panel) hanya diizinkan dari IP dalam daftar.
 *
 * Format (env ADMIN_IP_WHITELIST, dipisah koma):
 * - IP lengkap : 203.0.113.10
 * - CIDR       : 203.0.113.0/24
 * - Prefix     : 203.0.113.  (semua IP berawalan itu)
 * Daftar kosong (default) = fitur mati, semua IP boleh.
 */
class EnsureAdminIpAllowed
{
    public function handle(Request $request, Closure $next): Response
    {
        $whitelist = (array) config('security.admin_ip_whitelist', []);

        if ($whitelist === [] || $this->allowed($request->ip(), $whitelist)) {
            return $next($request);
        }

        abort(403, 'Akses ke portal admin dibatasi berdasarkan alamat IP.');
    }

    protected function allowed(?string $ip, array $whitelist): bool
    {
        if ($ip === null || $ip === '') {
            return false;
        }

        foreach ($whitelist as $pattern) {
            $pattern = trim((string) $pattern);

            if ($pattern === '' || strcasecmp($ip, $pattern) === 0) {
                return true;
            }

            if (str_ends_with($pattern, '.*') && str_starts_with($ip, rtrim($pattern, '*'))) {
                return true;
            }

            if (str_ends_with($pattern, '.') && str_starts_with($ip.'.', $pattern)) {
                return true;
            }

            if (str_contains($pattern, '/') && $this->inCidr($ip, $pattern)) {
                return true;
            }
        }

        return false;
    }

    protected function inCidr(string $ip, string $cidr): bool
    {
        [$subnet, $bits] = explode('/', $cidr, 2);

        if (filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4) === false
            || filter_var($subnet, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4) === false) {
            return false; // IPv6 tidak didukung matcher sederhana ini
        }

        $mask = (int) $bits;
        if ($mask < 0 || $mask > 32) {
            return false;
        }

        $ipLong = ip2long($ip) & $this->mask($mask);
        $subnetLong = ip2long($subnet) & $this->mask($mask);

        return $ipLong === $subnetLong;
    }

    protected function mask(int $bits): int
    {
        return $bits === 0 ? 0 : (-1 << (32 - $bits)) & 0xFFFFFFFF;
    }
}
