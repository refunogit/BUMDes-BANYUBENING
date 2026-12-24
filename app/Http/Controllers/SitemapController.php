<?php

namespace App\Http\Controllers;

use App\Enums\ProductStatus;
use App\Models\GalleryAlbum;
use App\Models\Post;
use App\Models\Product;
use App\Models\Unit;
use Symfony\Component\HttpFoundation\StreamedResponse;

/**
 * Sitemap XML untuk SEO (PRD: SEO dasar, meta & sitemap).
 *
 * System design anti memory-leak: respons DI-STREAM dan setiap tabel dibaca
 * dengan cursor lazy() (per 500 baris) — memori tetap konstan berapa pun
 * jumlah unit/produk/berita, bukan memuat seluruh baris ke RAM.
 */
class SitemapController extends Controller
{
    public function index(): StreamedResponse
    {
        $baseUrl = rtrim((string) config('app.url'), '/');

        return response()->stream(function () use ($baseUrl) {
            $url = function (string $loc, ?string $lastmod = null, string $priority = '0.5'): void {
                echo '<url><loc>'.htmlspecialchars($loc, ENT_XML1, 'UTF-8').'</loc>';
                if ($lastmod !== null && $lastmod !== '') {
                    echo '<lastmod>'.$lastmod.'</lastmod>';
                }
                echo '<priority>'.$priority.'</priority></url>'."\n";
            };

            echo '<?xml version="1.0" encoding="UTF-8"?>'."\n";
            echo '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'."\n";

            foreach ([
                ['', '1.0'],
                ['/tentang', '0.8'],
                ['/unit-usaha', '0.9'],
                ['/produk', '0.9'],
                ['/informasi', '0.8'],
                ['/galeri', '0.6'],
                ['/infografis', '0.8'],
                ['/dokumen', '0.5'],
                ['/kontak', '0.6'],
            ] as [$path, $priority]) {
                $url($baseUrl.$path, null, $priority);
            }

            Unit::query()->where('is_active', true)->lazy(500)
                ->each(fn (Unit $u) => $url($baseUrl.'/unit-usaha/'.$u->slug, (string) $u->updated_at?->toAtomString(), '0.7'));

            Product::query()->where('status', ProductStatus::Tersedia->value)->lazy(500)
                ->each(fn (Product $p) => $url($baseUrl.'/produk/'.$p->slug, (string) $p->updated_at?->toAtomString(), '0.6'));

            Post::query()->published()->lazy(500)
                ->each(fn (Post $p) => $url($baseUrl.'/informasi/'.$p->slug, (string) $p->updated_at?->toAtomString(), '0.7'));

            GalleryAlbum::query()->where('is_active', true)->lazy(500)
                ->each(fn (GalleryAlbum $a) => $url($baseUrl.'/galeri/'.$a->slug, (string) $a->updated_at?->toAtomString(), '0.5'));

            echo '</urlset>';
        }, 200, ['Content-Type' => 'application/xml; charset=UTF-8']);
    }
}
