<?php

namespace App\Http\Controllers\Admin;

use App\Enums\PostCategory;
use App\Enums\PostStatus;
use App\Http\Controllers\Controller;
use App\Http\Requests\PostRequest;
use App\Models\AuditLog;
use App\Models\Post;
use App\Support\FileUpload;
use App\Support\HtmlSanitizer;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Str;
use Illuminate\View\View;

class PostController extends Controller
{
    public function index(Request $request): View
    {
        $posts = Post::query()
            ->with('author:id,name')
            ->when($request->filled('q'), fn ($q) => $q->where('title', 'like', '%'.$request->string('q').'%'))
            ->when($request->filled('status'), fn ($q) => $q->where('status', $request->string('status')))
            ->when($request->filled('category'), fn ($q) => $q->where('category', $request->string('category')))
            ->latest('updated_at')
            ->paginate(15)
            ->withQueryString();

        return view('admin.posts.index', [
            'posts' => $posts,
            'categories' => PostCategory::cases(),
            'statuses' => PostStatus::cases(),
        ]);
    }

    public function create(): View
    {
        return view('admin.posts.form', [
            'post' => new Post(['status' => PostStatus::Draft->value, 'category' => PostCategory::Activity->value]),
            'categories' => PostCategory::cases(),
            'statuses' => PostStatus::cases(),
        ]);
    }

    public function store(PostRequest $request): RedirectResponse
    {
        /** @var \App\Models\User $user */
        $user = $request->user();
        $data = $this->prepareData($request, $user);

        // Editor boleh membuat draft; publikasi langsung hanya admin.
        if ($data['status'] === PostStatus::Published->value && ! $user->isAdmin()) {
            $data['status'] = PostStatus::Draft->value;
        }

        $post = Post::query()->create($data);

        AuditLog::record([
            'user_id' => $user->id,
            'action' => 'post.created',
            'subject_type' => 'post',
            'subject_id' => $post->id,
            'description' => 'Membuat berita: '.$post->title,
        ]);

        return redirect()->route('admin.posts.edit', $post)->with('status', 'Berita berhasil dibuat.');
    }

    public function edit(Post $post): View
    {
        return view('admin.posts.form', [
            'post' => $post,
            'categories' => PostCategory::cases(),
            'statuses' => PostStatus::cases(),
        ]);
    }

    public function update(PostRequest $request, Post $post): RedirectResponse
    {
        /** @var \App\Models\User $user */
        $user = $request->user();
        $data = $this->prepareData($request, $user);

        // Editor tidak dapat mem-publish langsung.
        if ($data['status'] === PostStatus::Published->value && ! $user->isAdmin() && $post->status !== PostStatus::Published->value) {
            $data['status'] = PostStatus::Draft->value;
        }

        $post->update($data);

        AuditLog::record([
            'user_id' => $user->id,
            'action' => 'post.updated',
            'subject_type' => 'post',
            'subject_id' => $post->id,
            'description' => 'Memperbarui berita: '.$post->title,
        ]);

        return redirect()->route('admin.posts.edit', $post)->with('status', 'Berita berhasil diperbarui.');
    }

    public function publish(Request $request, Post $post): RedirectResponse
    {
        $this->authorize('publish', $post);

        $post->update([
            'status' => PostStatus::Published->value,
            'published_at' => $post->published_at ?? now(),
        ]);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'post.published',
            'subject_type' => 'post',
            'subject_id' => $post->id,
            'description' => 'Mempublikasikan berita: '.$post->title,
        ]);

        return redirect()->back()->with('status', 'Berita dipublikasikan.');
    }

    public function destroy(Request $request, Post $post): RedirectResponse
    {
        FileUpload::delete($post->featured_image);
        $post->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'post.deleted',
            'subject_type' => 'post',
            'subject_id' => $post->id,
            'description' => 'Menghapus berita: '.$post->title,
        ]);

        return redirect()->route('admin.posts.index')->with('status', 'Berita dihapus.');
    }

    private function prepareData(PostRequest $request, \App\Models\User $user): array
    {
        $validated = $request->validated();
        $post = $request->route('post');

        $data = [
            'title' => $validated['title'],
            'category' => $validated['category'],
            'excerpt' => $validated['excerpt'] ?? Str::limit(strip_tags((string) ($validated['body'] ?? '')), 160),
            'body' => HtmlSanitizer::clean($validated['body'] ?? null),
            'status' => $validated['status'],
            'published_at' => $validated['published_at'] ?? null,
            'author_id' => $post?->author_id ?? $user->id,
        ];

        if ($request->hasFile('featured_image')) {
            $data['featured_image'] = FileUpload::image($request->file('featured_image'), 'posts', $post?->featured_image);
        }

        // Publikasi/scheduling: timestamp terbit diisi otomatis saat status published.
        if ($data['status'] === PostStatus::Published->value && empty($data['published_at'])) {
            $data['published_at'] = $post?->published_at ?? now();
        }

        return $data;
    }
}
