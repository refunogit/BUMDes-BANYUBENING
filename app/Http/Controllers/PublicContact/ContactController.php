<?php

namespace App\Http\Controllers;

use App\Http\Requests\ContactMessageRequest;
use App\Models\Message;
use App\Models\Setting;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

/**
 * Formulir kontak (opsional, rate limited, honeypot anti-spam).
 * Identitas kontak = placeholder sampai dikonfirmasi BUMDes.
 */
class ContactController extends Controller
{
    public function index(Request $request): View
    {
        return view('contact.index', [
            'settings' => Setting::all()->mapWithKeys(fn ($s) => [$s->key => $s->value]),
        ]);
    }

    public function store(ContactMessageRequest $request): RedirectResponse
    {
        $message = Message::query()->create([
            ...$request->only('name', 'email', 'phone', 'subject', 'body'),
            'ip_address' => $request->ip(),
        ]);

        // Mailer log di dev; di production dikirim ke email admin (konfigurasi .env).
        if (config('mail.default') !== 'log') {
            \Illuminate\Support\Facades\Mail::raw(
                "Pesan baru dari website BUMDes.\n\nNama: {$message->name}\nEmail: {$message->email}\nTelepon: {$message->phone}\n\n{$message->body}",
                function ($mail) use ($message) {
                    $mail->to(config('mail.from.address'))->subject('Pesan baru: '.($message->subject ?: 'Kontak website'));
                },
            );
        }

        return redirect()->route('contact')->with('status', 'Terima kasih, pesan Anda telah terkirim. Kami akan merespons secepatnya.');
    }
}
