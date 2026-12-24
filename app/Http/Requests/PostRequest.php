<?php

namespace App\Http\Requests;

use App\Enums\PostCategory;
use App\Enums\PostStatus;
use App\Rules\ValidRichText;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class PostRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        $post = $this->route('post');

        return [
            'title' => ['required', 'string', 'min:5', 'max:150'],
            'category' => ['required', Rule::enum(PostCategory::class)],
            'excerpt' => ['nullable', 'string', 'max:300'],
            'body' => ['nullable', 'string', 'max:60000', new ValidRichText],
            'featured_image' => [
                Rule::when($this->isMethod('POST') || $this->boolean('replace_image'), [
                    'nullable', 'image', 'mimes:jpg,jpeg,png,webp', 'max:'.(int) config('security.upload_max_kb', 2048),
                ], ['nullable']),
            ],
            'status' => ['required', Rule::enum(PostStatus::class)],
            'published_at' => ['nullable', 'date'],
        ];
    }

    public function attributes(): array
    {
        return [
            'excerpt' => 'ringkasan',
            'body' => 'isi berita',
            'featured_image' => 'gambar utama',
            'published_at' => 'tanggal terbit',
        ];
    }
}
