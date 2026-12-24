@extends('layouts.admin')

@section('title', 'Reset Tagihan Listrik')

@section('content')
    <h1 class="text-2xl font-extrabold">Reset Tagihan Listrik</h1>
    <p class="mt-1 text-sm text-ink-500">Menghapus tagihan pada satu periode sekaligus. <strong>Data pelanggan (nama + ID) tetap tersimpan</strong> — admin tinggal mengisi nominal bulan berikutnya. Reset juga berjalan otomatis tiap tanggal 1 pukul 00:05 WIB via cron.</p>

    <div class="card mt-6 max-w-xl p-6">
        @if ($periods->isEmpty())
            <p class="text-sm text-ink-500">Belum ada periode tagihan tersimpan.</p>
        @else
            <form method="POST" action="{{ route('admin.electricity-bills.reset') }}" class="space-y-4">
                @csrf
                <div>
                    <label for="period" class="label">Pilih periode yang dihapus</label>
                    <select id="period" name="period" required class="select" aria-required="true">
                        @foreach ($periods as $p)
                            <option value="{{ $p }}">{{ $p }}</option>
                        @endforeach
                    </select>
                </div>
                <div class="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
                    <p class="font-bold"><i data-lucide="alert-triangle" class="mr-1 inline h-4 w-4" aria-hidden="true"></i> Perhatian</p>
                    <p class="mt-1">Seluruh tagihan pada periode terpilih akan dihapus permanen dan tidak dapat dikembalikan. Warga tidak dapat mengecek tagihan periode tersebut lagi.</p>
                </div>
                <button type="submit" class="btn-danger w-full"><i data-lucide="refresh-cw" class="h-4 w-4"></i> Reset Periode Terpilih</button>
            </form>
        @endif
    </div>
@endsection
