<?php

namespace App\Support;

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Storage;
use Intervention\Image\Drivers\Gd\Driver;
use Intervention\Image\ImageManager;

/**
 * Penanganan penyimpanan berkas + KOMPRESI OTOMATIS (Storage Lifecycle):
 * - Foto dari HP (4-8 MB) di-scaleDown maks 1200px & dikompres ke WebP
 *   kualitas 80 (hasil ~250 KB) sebelum masuk storage/app/public.
 * - Re-encode piksel oleh Intervention Image sekaligus menghancurkan
 *   kode malware yang menyusup di metadata file gambar.
 * - Nama file selalu acak (hash-style) — bukan nama asli pengguna.
 * - SVG/logo vektor dilewati kompresi (disimpan apa adanya).
 * - Dokumen PDF tidak dikompres; hanya nama acak.
 */
class FileUpload
{
    /** Simpan gambar (terkompresi) ke disk public dan kembalikan path relatifnya. */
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
        $path = self::storeRaw($file, $directory);

        if ($old) {
            self::delete($old);
        }

        return $path;
    }

    /** Kompresi gambar raster; fallback aman bila GD/WebP tidak tersedia. */
    protected static function store(UploadedFile $file, string $directory): string
    {
        $ext = strtolower($file->getClientOriginalExtension() ?: $file->extension());
        $baseName = now()->format('YmdHis').'-'.bin2hex(random_bytes(6));

        // Vektor/format tanpa re-encode → simpan apa adanya (nama tetap acak).
        if (in_array($ext, ['svg', 'gif', 'avif'], true) || ! class_exists(ImageManager::class)) {
            return self::storeRaw($file, $directory, $baseName);
        }

        try {
            $image = (new ImageManager(new Driver()))->read($file->getPathname());
            $image->scaleDown(width: (int) config('security.image_max_width', 1200));
            $encoded = $image->toWebp((int) config('security.image_quality', 80));

            $name = $baseName.'.webp';
            Storage::disk('public')->put($directory.'/'.$name, (string) $encoded);

            return $directory.'/'.$name;
        } catch (\Throwable) {
            // GD tidak tersedia / format tak didukung: simpan asli (tetap aman
            // karena validasi mimes di FormRequest sudah ketat).
            return self::storeRaw($file, $directory, $baseName);
        }
    }

    protected static function storeRaw(UploadedFile $file, string $directory, ?string $baseName = null): string
    {
        $ext = strtolower($file->getClientOriginalExtension() ?: $file->extension());
        $name = ($baseName ?? now()->format('YmdHis').'-'.bin2hex(random_bytes(6))).'.'.$ext;

        $file->storeAs($directory, $name, 'public');

        return $directory.'/'.$name;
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
