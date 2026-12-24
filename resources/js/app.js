/**
 * Frontend BUMDes BANYU BENING
 * - Alpine.js: interaksi ringan (menu mobile, modal, tabs)
 * - Lucide: ikon
 * - Chart.js: infografis statistik (di-init khusus halaman infografis)
 */
import Alpine from 'alpinejs';
import { createIcons, icons } from 'lucide';
import Chart from 'chart.js/auto';

window.Alpine = Alpine;
window.Chart = Chart;

// Konfigurasi global Chart.js agar label mudah dibaca.
Chart.defaults.font.family = "'Inter Variable', ui-sans-serif, system-ui, sans-serif";
Chart.defaults.color = '#37423b';
Chart.defaults.plugins.legend.labels.boxWidth = 12;

Alpine.start();

// Lucide icons dipasang setelah DOM siap; dipanggil ulang setelah navigasi.
document.addEventListener('DOMContentLoaded', () => createIcons({ icons }));
document.addEventListener('alpine:navigated', () => createIcons({ icons }));

// Helper kecil: format Rupiah untuk tooltip Chart.js (dipanggil dari blade).
window.formatRupiah = (value) => 'Rp ' + new Intl.NumberFormat('id-ID').format(value ?? 0);
