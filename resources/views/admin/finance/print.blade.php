{{--
    Halaman unduh/etak Laporan Keuangan (khusus Super Admin).
    Dibuka di tab baru -> dialog cetak browser -> simpan sebagai PDF.
    Tidak dipublikasikan (route berada di dalam panel admin).
--}}
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <title>Laporan Keuangan {{ $period }} — {{ $siteName }}</title>
    <style>
        * { font-family: Georgia, 'Times New Roman', serif; }
        body { margin: 32px; color: #0f172a; }
        h1 { font-size: 20px; margin: 0; text-align: center; }
        h2 { font-size: 15px; margin: 22px 0 6px; border-bottom: 2px solid #047857; padding-bottom: 4px; color: #047857; }
        .kop { text-align: center; border-bottom: 3px double #0f172a; padding-bottom: 10px; margin-bottom: 20px; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { border: 1px solid #94a3b8; padding: 6px 8px; text-align: left; }
        td.num { text-align: right; font-variant-numeric: tabular-nums; }
        tr.total td { font-weight: bold; background: #ecfdf5; }
        .notes p { margin: 6px 0; font-size: 13px; }
        .ttd { margin-top: 48px; display: flex; justify-content: space-between; font-size: 13px; }
        @media print { .no-print { display: none; } body { margin: 12mm; } }
    </style>
</head>
<body>
    <div class="kop">
        <h1>LAPORAN KEUANGAN {{ strtoupper($siteName) }}</h1>
        <p>Periode: {{ $period }}</p>
        <p style="font-size:12px">Dokumen internal — diunduh dari panel admin pada {{ now()->translatedFormat('d F Y H:i') }} WIB</p>
    </div>

    <div class="no-print" style="margin-bottom:16px">
        <button onclick="window.print()" style="padding:8px 16px;background:#047857;color:#fff;border:none;border-radius:8px;font-weight:bold;cursor:pointer">🖨️ Cetak / Simpan PDF</button>
        <button onclick="window.close()" style="padding:8px 16px;background:#e2e8f0;border:none;border-radius:8px;cursor:pointer">Tutup</button>
    </div>

    @foreach (['laba_rugi' => 'LAPORAN LABA RUGI', 'arus_kas' => 'LAPORAN ARUS KAS', 'neraca' => 'NERACA (POSISI KEUANGAN)', 'perubahan_modal' => 'LAPORAN PERUBAHAN MODAL'] as $typeKey => $typeLabel)
        @if (($rows[$typeKey] ?? collect())->isNotEmpty())
            <h2>{{ $typeLabel }}</h2>
            <table>
                <thead><tr><th style="width:45%">Uraian</th><th style="width:35%">Jumlah (Rp)</th><th>Keterangan</th></tr></thead>
                <tbody>
                    @foreach ($rows[$typeKey] as $row)
                        <tr class="{{ $row->is_total ? 'total' : '' }}">
                            <td>{{ $row->label }}</td>
                            <td class="num">{{ $row->amount === null ? '—' : number_format($row->amount, 0, ',', '.') }}</td>
                            <td>{{ $row->is_total ? 'Subtotal/Total' : ($row->item_group ?? '') }}</td>
                        </tr>
                    @endforeach
                </tbody>
            </table>
        @endif
    @endforeach

    @if ($notes->isNotEmpty())
        <h2>CATATAN ATAS LAPORAN KEUANGAN</h2>
        <div class="notes">
            @foreach ($notes as $note)
                <p><strong>{{ $note->title }}.</strong> {{ $note->description }}</p>
            @endforeach
        </div>
    @endif

    <div class="ttd">
        <div>Disusun oleh,<br><br><br>(________________________)</div>
        <div>Mengetahui,<br>Pengurus BUMDes<br><br><br>(________________________)</div>
    </div>

    <script>document.addEventListener('DOMContentLoaded', () => setTimeout(() => window.print(), 400));</script>
</body>
</html>
