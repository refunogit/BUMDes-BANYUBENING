<?php

namespace App\Support;

/**
 * Sanitasi ringan HTML rich text (tanpa paket eksternal).
 * Jangan mempercayai HTML dari editor: tag tak diizinkan dibuang,
 * atribut event (on*) dan URL javascript: dibersihkan (AGENTS.md §9).
 *
 * v3.3.3: mendukung konten editor gaya Word (toolbar admin) —
 * - <font size/color/face> dari execCommand dikonversi menjadi <span style>.
 * - Atribut style DISENSARI (whitelist properti): color, font-size,
 *   font-family, text-align, background-color. Properti lain dibuang.
 */
class HtmlSanitizer
{
    /** Properti CSS yang diizinkan pada atribut style hasil editor. */
    private const ALLOWED_STYLES = ['color', 'font-size', 'font-family', 'text-align', 'background-color'];

    public static function clean(?string $html): string
    {
        $html = (string) $html;
        if ($html === '') {
            return '';
        }

        // Buang script/style utuh sebelum strip tag lain.
        $html = preg_replace('#<(script|style)\b[^>]*>.*?</\1>#is', '', $html) ?? '';

        // Konversi <font size="n" color=".." face=".."> (hasil execCommand)
        // menjadi <span style="..."> dengan properti yang diizinkan saja.
        $html = preg_replace_callback(
            '#<font\b([^>]*)>(.*?)</font>#is',
            function (array $m): string {
                $attrs = $m[1];
                $inner = $m[2];
                $styles = [];

                if (preg_match('/\bsize\s*=\s*["\']?([1-7])["\']?/i', $attrs, $sm)) {
                    // Pemetaan ukuran font HTML klasik 1-7 ke px.
                    $map = [1 => '12px', 2 => '14px', 3 => '16px', 4 => '18px', 5 => '22px', 6 => '28px', 7 => '36px'];
                    $styles[] = 'font-size: '.$map[(int) $sm[1]];
                }
                if (preg_match('/\bcolor\s*=\s*["\']?([^"\'\s>]+)["\']?/i', $attrs, $cm)) {
                    $styles[] = 'color: '.htmlspecialchars($cm[1], ENT_QUOTES, 'UTF-8', false);
                }
                if (preg_match('/\bface\s*=\s*["\']([^"\']+)["\']/i', $attrs, $fm)) {
                    $styles[] = 'font-family: '.htmlspecialchars($fm[1], ENT_QUOTES, 'UTF-8', false);
                }

                return $styles === []
                    ? '<span>'.$inner.'</span>'
                    : '<span style="'.implode('; ', $styles).'">'.$inner.'</span>';
            },
            $html,
        ) ?? '';

        $allowed = '<'.implode('><', config('security.rich_text_allowed_tags', ['p', 'br', 'strong', 'em', 'ul', 'ol', 'li', 'a', 'h2', 'h3'])).'>';

        $html = strip_tags($html, $allowed);

        // Buang atribut event handler (onclick, onerror, dst).
        $html = preg_replace('/\son\w+\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)/i', '', $html) ?? '';

        // Buang URL berbahaya pada atribut href/src.
        $html = preg_replace('/(href|src)\s*=\s*(?:"\s*(javascript|data):[^"]*"|\'\s*(javascript|data):[^\']*\')/i', '$1="#"', $html) ?? '';

        // Filter atribut style: hanya properti pada whitelist yang dipertahankan.
        $html = preg_replace_callback(
            '/\sstyle\s*=\s*("([^"]*)"|\'([^\']*)\')/i',
            function (array $m): string {
                $raw = $m[2] !== '' ? $m[2] : $m[3];
                $kept = [];
                foreach (explode(';', $raw) as $declaration) {
                    $parts = explode(':', $declaration, 2);
                    if (count($parts) !== 2) {
                        continue;
                    }
                    $property = strtolower(trim($parts[0]));
                    $value = trim($parts[1]);
                    if (in_array($property, self::ALLOWED_STYLES, true) && preg_match('/^[\w\s.,#%()\-"\'\/]+$/', $value)) {
                        $kept[] = $property.': '.$value;
                    }
                }

                return $kept === [] ? '' : ' style="'.implode('; ', $kept).'"';
            },
            $html,
        ) ?? '';

        return trim($html);
    }
}
