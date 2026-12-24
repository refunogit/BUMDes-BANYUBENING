<?php

namespace App\Http\Middleware;

use App\Models\DailyVisit;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Penghitung kunjungan harian anonim (tanpa cookie pelacak / data pribadi).
 * Hanya GET 200 pada halaman publik; kegagalan tidak boleh memutus halaman.
 */
class TrackDailyVisit
{
    public function handle(Request $request, Closure $next): Response
    {
        $response = $next($request);

        if ($request->isMethod('GET') && ! $request->is('admin*') && ! $request->is('up') && $response->getStatusCode() === 200) {
            try {
                $path = mb_substr($request->path() === '/' ? 'home' : $request->path(), 0, 191);

                $visit = DailyVisit::query()
                    ->where('visit_date', today()->toDateString())
                    ->where('path', $path)
                    ->first();

                if ($visit) {
                    $visit->increment('visits');
                } else {
                    DailyVisit::query()->create(['visit_date' => today()->toDateString(), 'path' => $path, 'visits' => 1]);
                }
            } catch (\Throwable) {
                // Penghitung kunjungan sengaja diam-diam diabaikan bila gagal.
            }
        }

        return $response;
    }
}
