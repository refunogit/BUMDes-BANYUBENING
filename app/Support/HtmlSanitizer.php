<?php

namespace App\Support;

/**
 * Sanitasi ringan HTML rich text (tanpa paket eksternal).
 * Jangan mempercayai HTML dari editor: tag tak diizinkan dibuang,
 * atribut event (on*) dan URL javascript: dibersihkan (AGENTS.md §9).
 */
class HtmlSanitizer
{
    public static function clean(?string $html): string
    {
        $html = (string) $html;
        if ($html === '') {
            return '';
        }

        $allowed = '<'.implode('><', config('security.rich_text_allowed_tags', ['p', 'br', 'strong', 'em', 'ul', 'ol', 'li', 'a', 'h2', 'h3'])).'>';

        // Buang script/style utuh sebelum strip tag lain.
        $html = preg_replace('#<(script|style)\b[^>]*>.*?</\1>#is', '', $html) ?? '';
        $html = strip_tags($html, $allowed);

        // Buang atribut event handler (onclick, onerror, dst).
        $html = preg_replace('/\son\w+\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)/i', '', $html) ?? '';

        // Buang URL berbahaya pada atribut href/src.
        $html = preg_replace('/(href|src)\s*=\s*(?:"\s*(javascript|data):[^"]*"|\'\s*(javascript|data):[^\']*\')/i', '$1="#"', $html) ?? '';

        // Buang style inline.
        $html = preg_replace('/\sstyle\s*=\s*(?:"[^"]*"|\'[^\']*\')/i', '', $html) ?? '';

        return trim($html);
    }
}
