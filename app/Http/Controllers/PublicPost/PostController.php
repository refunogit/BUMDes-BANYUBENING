<?php

namespace App\Http\Controllers;

use App\Enums\PostCategory;
use App\Enums\PostStatus;
use App\Models\Post;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;
use Illuminate\View\View;

/**
 * Daftar & detail berita/kegiatan/pengumuman (status published saja).
 */
class PostController extends Controller
{
    public function index(Request $request): View
    {
        $validated = $request->validate([
            'q' => ['nullable', 'string', 'max:100'],
            'kategori' => ['nullable', Rule::in(array_column(PostCategory::cases(), 'value'))],
        ]);

        $posts = Post::query()
            ->published()
            ->when($validated['q'] ?? null, fn ($q, $term) => $q->where(fn ($qq) => $qq
                ->where('title', 'like', '%'.$term.'%')
                ->orWhere('excerpt', 'like', '%'.$term.'%')))
            ->when($validated['kategori'] ?? null, fn ($q, $cat) => $q->where('category', $cat))
            ->latest('published_at')
            ->paginate(9)
            ->withQueryString();

        return view('posts.index', [
            'posts' => $posts,
            'categories' => PostCategory::cases(),
            'search' => $validated['q'] ?? null,
            'selectedCategory' => $validated['kategori'] ?? null,
        ]);
    }

    public function show(Request $request, Post $post): View
    {
        abort_unless($post->status === PostStatus::Published, 404);

        // Penghitung pembaca (views_count) — angka bulat sederhana.
        $post->increment('views_count');

        $related = Post::query()
            ->published()
            ->where('category', $post->category)
            ->where('id', '!=', $post->id)
            ->latest('published_at')
            ->limit(3)
            ->get();

        return view('posts.show', ['post' => $post->load('author:id,name'), 'related' => $related]);
    }
}
