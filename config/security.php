<?php

return [

    /*
    |--------------------------------------------------------------------------
    | Keamanan Aplikasi
    |--------------------------------------------------------------------------
    | Konfigurasi keamanan sesuai AGENTS.md: rate limit login, sanitasi
    | rich text, dan batas unggah berkas.
    */

    // Jumlah maksimal percobaan login gagal per menit (per IP & per identitas).
    'login_max_attempts' => env('LOGIN_MAX_ATTEMPTS', 5),

    // Panjang minimum password yang disarankan (informasional).
    'password_min_chars' => 10,

    /*
    | Tag HTML yang diizinkan pada konten rich text (body berita).
    | Semua tag di luar daftar ini akan dihapus saat penyimpanan;
    | atribut event (on*) dan javascript: URL selalu dibuang.
    */
    'rich_text_allowed_tags' => [
        'p', 'br', 'strong', 'b', 'em', 'i', 'u', 's', 'ul', 'ol', 'li',
        'h2', 'h3', 'h4', 'blockquote', 'a', 'img', 'figure', 'figcaption',
        'table', 'thead', 'tbody', 'tr', 'th', 'td', 'hr', 'span', 'div',
    ],

    // Ukuran maksimal gambar unggahan (kilobyte). Default 2048 KB = 2 MB.
    'upload_max_kb' => env('UPLOAD_MAX_KB', 2048),

    /*
    | Kompresi otomatis (Intervention Image): lebar maksimum foto (px) dan
    | kualitas WebP/JPEG. Foto HP 4-8 MB menjadi ~250 KB sebelum disimpan.
    */
    'image_max_width' => (int) env('IMAGE_MAX_WIDTH', 1200),
    'image_quality' => (int) env('IMAGE_QUALITY', 80),

    /*
    | BSSN — Pembatasan IP Opsional: daftar IP yang boleh mengakses portal
    | admin (login + panel). Dipisah koma; mendukung IP lengkap, CIDR (x.x.x.x/24),
    | dan prefix (x.x.x.). KOSONG (default) = fitur mati, semua IP boleh.
    */
    'admin_ip_whitelist' => array_values(array_filter(array_map(
        'trim',
        explode(',', (string) env('ADMIN_IP_WHITELIST', '')),
    ))),
];
