<?php

namespace App\Support;

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Storage;

/**
 * Helper unggah berkas: validasi MIME terjadi di FormRequest;
 * di sini hanya penanganan penyimpanan ke disk public + hapus lama.
 */
class FileUpload
{
    /** Simpan gambar ke disk public dan kembalikan path relatifnya. */
    public static function image(UploadedFile $file, string $directory, ?string $old = null): string
    {
        $path = self::store($file, $directory);

        if ($old) {
            self::delete($old);
        }

        return $path;
    }

    /** Simpan dokumen (pdf) ke disk public dan kembalikan path relatifnya. */
    public static function document(UploadedFile $file, string $directory, ?string $old = null): string
    {
        $path = self::store($file, $directory);

        if ($old) {
            self::delete($old);
        }

        return $path;
    }

    protected static function store(UploadedFile $file, string $directory): string
    {
        // Nama acak + ekstensi asli untuk menghindari path traversal.
        $filename = now()->format('YmdHis').'-'.bin2hex(random_bytes(6)).'.'.strtolower($file->getClientOriginalExtension() ?: $file->extension());

        return $file->storeAs($directory, $filename, 'public');
    }

    public static function delete(?string $path): void
    {
        if ($path && Storage::disk('public')->exists($path)) {
            Storage::disk('public')->delete($path);
        }
    }

    /** URL publik berkas (mendukung storage:link). */
    public static function url(?string $path): ?string
    {
        return $path ? Storage::disk('public')->url($path) : null;
    }
}
