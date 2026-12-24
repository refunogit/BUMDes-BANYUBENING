/**
 * Frontend BUMDes BANYU BENING
 * - Alpine.js + Intersect (scroll reveal & counter) + Collapse (accordion FAQ)
 * - Lucide: ikon
 * - Chart.js: infografis statistik (di-init khusus halaman infografis)
 */
import Alpine from 'alpinejs';
import Intersect from '@alpinejs/intersect';
import Collapse from '@alpinejs/collapse';
import { createIcons, icons } from 'lucide';
import Chart from 'chart.js/auto';

window.Alpine = Alpine;
window.Chart = Chart;

// Konfigurasi global Chart.js agar label mudah dibaca.
Chart.defaults.font.family = "'Inter Variable', ui-sans-serif, system-ui, sans-serif";
Chart.defaults.color = '#334155';
Chart.defaults.plugins.legend.labels.boxWidth = 12;

// Komponen Alpine: scroll-reveal fade-up (bagian muncul saat digulir).
Alpine.data('reveal', () => ({
    shown: false,
}));

// Komponen Alpine: animated counter 0 -> target saat masuk viewport.
Alpine.data('counter', (target = 0) => ({
    shown: false,
    value: 0,
    target: Number(target) || 0,
    run() {
        const start = performance.now();
        const duration = 1200;
        const step = (t) => {
            const progress = Math.min(1, (t - start) / duration);
            // ease-out cubic: naik mulus lalu melambat di akhir.
            this.value = Math.round(this.target * (1 - Math.pow(1 - progress, 3)));
            if (progress < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
    },
}));

// Komponen Alpine: drag & drop image upload + live preview (dimensi & ukuran).
Alpine.data('uploader', ({ current = null } = {}) => ({
    dragging: false,
    preview: null,
    info: null,
    current: current || null,
    picked(files) {
        const file = files && files[0];
        if (!file) return;
        if (this.preview) URL.revokeObjectURL(this.preview);
        this.preview = URL.createObjectURL(file);
        const image = new Image();
        image.onload = () => {
            this.info = {
                width: image.naturalWidth,
                height: image.naturalHeight,
                kb: Math.round(file.size / 1024),
            };
        };
        image.src = this.preview;
    },
}));

Alpine.plugin(Intersect);
Alpine.plugin(Collapse);
Alpine.start();

// Lucide icons dipasang setelah DOM siap; dipanggil ulang setelah navigasi.
document.addEventListener('DOMContentLoaded', () => createIcons({ icons }));
document.addEventListener('alpine:navigated', () => createIcons({ icons }));

// Helper kecil: format Rupiah untuk tooltip Chart.js (dipanggil dari blade).
window.formatRupiah = (value) => 'Rp ' + new Intl.NumberFormat('id-ID').format(value ?? 0);
