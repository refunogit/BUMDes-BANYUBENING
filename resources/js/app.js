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

// Komponen Alpine: jam digital langsung (jam, menit, detik) zona waktu lokal (WIB).
Alpine.data('clock', () => ({
    time: '00:00:00',
    date: '—',
    init() {
        const update = () => {
            const now = new Date();
            this.time = now.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false, timeZone: 'Asia/Jakarta' });
            this.date = now.toLocaleDateString('id-ID', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Jakarta' });
        };
        update();
        setInterval(update, 1000);
    },
}));

// Komponen Alpine: sakelar mode gelap/terang (tersimpan di localStorage).
Alpine.data('themeToggle', () => ({
    dark: document.documentElement.classList.contains('dark'),
    toggle() {
        this.dark = !this.dark;
        document.documentElement.classList.toggle('dark', this.dark);
        localStorage.setItem('bumdes-theme', this.dark ? 'dark' : 'light');
    },
}));

// Komponen Alpine: carousel pengurus + pop-out profil saat kartu diklik.
Alpine.data('staffCarousel', ({ staff = [] } = {}) => ({
    staff,
    open: null,
    next() {
        if (this.open === null) return (this.open = 0);
        this.open = (this.open + 1) % this.staff.length;
        this.scrollTo(this.open);
    },
    prev() {
        if (this.open === null) return (this.open = 0);
        this.open = (this.open - 1 + this.staff.length) % this.staff.length;
        this.scrollTo(this.open);
    },
    scrollTo(index) {
        const track = this.$refs.track;
        const card = track && track.children[index];
        if (card) card.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
    },
}));

// Komponen Alpine: editor rich text gaya Word (toolbar: font, ukuran, warna,
// rata, heading, list, tautan). Tanpa paket eksternal — contenteditable +
// document.execCommand; disanitasi ulang di server (HtmlSanitizer).
Alpine.data('wysiwyg', ({ value = '', placeholder = '' } = {}) => ({
    html: value,
    placeholder,
    currentBlock: 'p',
    init() {
        const form = this.$root.closest('form');
        if (form) {
            // Pastikan textarea tersembunyi berisi HTML terbaru sebelum dikirim.
            form.addEventListener('submit', () => this.sync());
        }
    },
    sync() {
        if (this.$refs.editor) this.html = this.$refs.editor.innerHTML;
        if (this.$refs.source) this.$refs.source.value = this.html;
    },
    onInput() {
        this.html = this.$refs.editor.innerHTML;
        this.$refs.source.value = this.html;
        this.refreshBlock();
    },
    exec(command, arg = null) {
        this.$refs.editor.focus();
        document.execCommand(command, false, arg);
        this.onInput();
    },
    refreshBlock() {
        const block = document.queryCommandValue('formatBlock').toLowerCase();
        this.currentBlock = ['h2', 'h3', 'h4', 'blockquote'].includes(block) ? block : 'p';
    },
    addLink() {
        const url = window.prompt('Tautan URL (https://...):', 'https://');
        if (url && url !== 'https://') this.exec('createLink', url);
    },
}))

// Komponen Alpine: animasi infografis laporan keuangan (counter & bar) saat digulir.
Alpine.data('financeAnim', () => ({
    shown: false,
    fmt(value) {
        return 'Rp ' + new Intl.NumberFormat('id-ID').format(Math.abs(Number(value) || 0));
    },
    pct(part, total) {
        if (!total) return 0;
        return Math.max(4, Math.min(100, Math.round((Math.abs(Number(part) || 0) / Math.abs(Number(total))) * 100)));
    },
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

// Animasi bar laporan keuangan: lebar bar dianimasikan saat elemen masuk viewport.
document.addEventListener('DOMContentLoaded', () => {
    const bars = document.querySelectorAll('[data-bar]');
    if (bars.length === 0) return;

    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            const bar = entry.target;
            bar.style.width = Math.max(4, Math.min(100, Number(bar.dataset.bar) || 0)) + '%';
            observer.unobserve(bar);
        });
    }, { threshold: 0.3 });

    bars.forEach((bar) => observer.observe(bar));
});

// Lucide icons dipasang setelah DOM siap; dipanggil ulang setelah navigasi.
document.addEventListener('DOMContentLoaded', () => createIcons({ icons }));
document.addEventListener('alpine:navigated', () => createIcons({ icons }));

// Helper kecil: format Rupiah untuk tooltip Chart.js (dipanggil dari blade).
window.formatRupiah = (value) => 'Rp ' + new Intl.NumberFormat('id-ID').format(value ?? 0);
