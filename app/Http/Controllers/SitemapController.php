<?php

namespace App\Http\Controllers;

use App\Enums\ProductStatus;
use App\Models\GalleryAlbum;
use App\Models\Post;
use App\Models\Product;
use App\Models\Unit;
use Illuminate\Http\Response;

/** Sitemap XML sederhana untuk SEO (PRD: SEO dasar, meta & sitemap). */
class SitemapController extends Controller
{
    public function index(): Response
    {
        $baseUrl = rtrim((string) config('app.url'), '/');

        $urls = collect([
            ['loc' => $baseUrl, 'priority' => '1.0'],
            ['loc' => $baseUrl.'/tentang', 'priority' => '0.8'],
            ['loc' => $baseUrl.'/unit-usaha', 'priority' => '0.9'],
            ['loc' => $baseUrl.'/produk', 'priority' => '0.9'],
            ['loc' => $baseUrl.'/informasi', 'priority' => '0.8'],
            ['loc' => $baseUrl.'/galeri', 'priority' => '0.6'],
            ['loc' => $baseUrl.'/infografis', 'priority' => '0.8'],
            ['loc' => $baseUrl.'/dokumen', 'priority' => '0.5'],
            ['loc' => $baseUrl.'/kontak', 'priority' => '0.6'],
        ]);

        Unit::query()->where('is_active', true)->get(['slug', 'updated_at'])
            ->each(fn ($u) => $urls->push(['loc' => $baseUrl.'/unit-usaha/'.$u->slug, 'lastmod' => optional($u->updated_at)->toAtomString(), 'priority' => '0.7']));

        Product::query()->where('status', ProductStatus::Tersedia->value)->get(['slug', 'updated_at'])
            ->each(fn ($p) => $urls->push(['loc' => $baseUrl.'/produk/'.$p->slug, 'lastmod' => optional($p->updated_at)->toAtomString(), 'priority' => '0.6']));

        Post::query()->published()->get(['slug', 'updated_at'])
            ->each(fn ($p) => $urls->push(['loc' => $baseUrl.'/informasi/'.$p->slug, 'lastmod' => optional($p->updated_at)->toAtomString(), 'priority' => '0.7']));

        GalleryAlbum::query()->where('is_active', true)->get(['slug', 'updated_at'])
            ->each(fn ($a) => $urls->push(['loc' => $baseUrl.'/galeri/'.$a->slug, 'lastmod' => optional($a->updated_at)->toAtomString(), 'priority' => '0.5']));

        $xml = view('sitemap', ['urls' => $urls]);

        return response($xml, 200, ['Content-Type' => 'application/xml; charset=UTF-8']);
    }
}
