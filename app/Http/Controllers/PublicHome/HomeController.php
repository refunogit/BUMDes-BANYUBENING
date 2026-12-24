<?php

namespace App\Http\Controllers;

use App\Enums\PostCategory;
use App\Models\DigitalService;
use App\Models\GalleryAlbum;
use App\Models\Post;
use App\Models\Setting;
use App\Models\Unit;
use App\Models\UnitCategory;
use App\Services\StatisticService;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\View\View;

class HomeController extends Controller
{
    public function index(Request $request): View
    {
        $loader = function () {
            return [
                'settings' => Setting::all()->mapWithKeys(fn ($s) => [$s->key => $s->value]),
                'unitCategories' => UnitCategory::query()->where('is_active', true)->orderBy('sort_order')->get(),
                'featuredUnits' => Unit::query()->where('is_active', true)->orderBy('sort_order')->limit(6)->get(),
                'featuredProducts' => \App\Models\Product::query()->public()->orderBy('sort_order')->limit(6)->with('unit')->get(),
                'latestActivities' => Post::query()->published()->where('category', PostCategory::Activity->value)->latest('published_at')->limit(3)->get(),
                'announcements' => Post::query()->published()->where('category', PostCategory::Announcement->value)->latest('published_at')->limit(4)->get(),
                'galleryAlbums' => GalleryAlbum::query()->where('is_active', true)->orderBy('sort_order')->limit(3)->with('photos')->get(),
                'villageStats' => \App\Models\VillageStatistic::query()->orderBy('urutan')->orderBy('id')->get(),
                // Layanan digital harian (promosi): pulsa, token listrik, e-wallet, BPJS, dll.
                'digitalServices' => DigitalService::query()->active()->available()->ordered()->get(),
            ];
        };

        // Cache hanya di production agar perubahan konten langsung terlihat saat dev.
        $data = app()->environment('production')
            ? Cache::remember('home.page', now()->addMinutes(10), $loader)
            : $loader();

        $data['summary'] = app(StatisticService::class)->summary();

        return view('home', $data);
    }
}
