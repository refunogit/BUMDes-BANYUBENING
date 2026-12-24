<?php

namespace App\Models;

use App\Enums\ComplaintCategory;
use App\Enums\ComplaintStatus;
use Illuminate\Database\Eloquent\Model;

/**
 * Pengaduan & aspirasi masyarakat (tabel `pengaduan`).
 * Nomor tiket format BMD-{tahun}-{ordinal}: BMD-2026-084.
 * Privasi pelapor: nama/kontak/isi HANYA di panel admin — halaman
 * pelacakan publik hanya menampilkan kategori, tanggal, status & balasan.
 */
class Complaint extends Model
{
    protected $table = 'pengaduan';

    protected $fillable = [
        'kode_tiket',
        'nama_pelapor',
        'kontak_pelapor',
        'kategori_aduan',
        'isi_aduan',
        'lampiran_foto_path',
        'status',
        'balasan_admin',
        'ip_address',
    ];

    protected $casts = [
        'status' => ComplaintStatus::class,
        'kategori_aduan' => ComplaintCategory::class,
    ];

    public function category(): ComplaintCategory
    {
        return $this->kategori_aduan;
    }

    /** Nomor tiket baru: ordinal per tahun, loop tahan penghapusan. */
    public static function nextTicketCode(): string
    {
        $year = now()->year;
        $ordinal = static::whereYear('created_at', $year)->count() + 1;

        do {
            $code = sprintf('BMD-%d-%03d', $year, $ordinal++);
        } while (static::where('kode_tiket', $code)->exists());

        return $code;
    }
}
