<?php

namespace App\Http\Controllers;

use App\Models\ElectricityBill;
use App\Models\ElectricityCustomer;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\View\View;

/**
 * Pembayaran Listrik Warga (halaman publik unit layanan):
 * warga mengetik NAMA + ID PELANGGAN lalu total tagihan tampil otomatis
 * (tagihan + admin bank + biaya layanan + denda bila sudah jatuh tempo).
 *
 * Keamanan & privasi (addendum v3.3):
 * - Lookup wajib NAMA persis + ID persis → orang lain tidak bisa menelusuri
 *   tagihan warga lain (anti penyalahgunaan identitas).
 * - Rate limit per IP; pesan gagal generik; validasi ketat (anti injection).
 * - Data tagihan bulanan direset otomatis tiap awal bulan (retensi minimal).
 */
class ElectricityCheckController extends Controller
{
    public function index(): View
    {
        return view('electricity.index', [
            'bill' => session('elec_bill'),
            'customer' => session('elec_customer'),
            'period' => session('elec_period'),
        ]);
    }

    public function check(Request $request): RedirectResponse
    {
        $validated = $request->validate([
            'name' => ['required', 'string', 'min:3', 'max:120'],
            'customer_code' => ['required', 'string', 'min:3', 'max:30', 'regex:/^[A-Za-z0-9\-\/\.]+$/'],
            // Honeypot anti-bot.
            'website' => ['prohibited'],
        ], [
            'customer_code.regex' => 'ID pelanggan hanya boleh huruf, angka, tanda hubung, garis miring, dan titik.',
            'website.prohibited' => 'Formulir tidak valid.',
        ]);

        $key = 'elec-check:'.$request->ip();
        if (RateLimiter::tooManyAttempts($key, 10)) {
            $seconds = RateLimiter::availableIn($key);

            throw \Illuminate\Validation\ValidationException::withMessages([
                'name' => 'Terlalu banyak percobaan. Coba lagi dalam '.$seconds.' detik.',
            ]);
        }
        RateLimiter::hit($key, 60);

        $code = strtoupper(trim($validated['customer_code']));
        $name = trim($validated['name']);

        // Nama dicocokkan longgar tapi tetap eksak setelah normalisasi spasi/huruf.
        $normalized = fn (string $s) => mb_strtolower(preg_replace('/\s+/', ' ', $s) ?? $s);

        $customer = ElectricityCustomer::query()
            ->where('customer_code', $code)
            ->where('is_active', true)
            ->first();

        $bill = $customer?->billFor(now()->format('Y-m'));

        if ($customer === null || $bill === null || $normalized($customer->name) !== $normalized($name)) {
            // Pesan generik: tidak membocorkan apakah ID ada / nama salah.
            return back()
                ->withInput($request->only('name', 'customer_code'))
                ->withErrors('Data tagihan tidak ditemukan. Periksa kembali nama & ID pelanggan, atau tagihan bulan ini mungkin belum diinput.');
        }

        RateLimiter::clear($key);

        return redirect()->route('electricity.check')->with([
            'elec_bill' => $bill,
            'elec_customer' => $customer,
            'elec_period' => $bill->period,
        ]);
    }
}
