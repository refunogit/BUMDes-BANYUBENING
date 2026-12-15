/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: ["./web/index.html", "./web/js/**/*.js"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "Consolas", "SFMono-Regular", "monospace"],
      },
      colors: {
        /* ── Palet identitas BUMDes Banyu Bening ──────────────────────────
           Empat warna sesuai permintaan, masing-masing dengan peran tetap:

           brand  (GREEN PLANT)  → warna utama: tombol aksi, navigasi aktif,
                                   status "lunas/tunai", pertumbuhan.
           sky    (SKY BLUE)     → informasi & kredibilitas: QRIS, data sekunder,
                                   tautan, aksen kartu informatif.
           gold   (GOLD)         → prestise & nilai uang: total, KPI keuangan,
                                   badge penting, garis kop laporan.
           sun    (YELLOW)       → perhatian & penanda: peringatan ringan,
                                   stok menipis, status menunggu.

           Varian 50–950 agar kontras teks tetap lolos WCAG AA pada mode
           terang maupun gelap. `ink` tetap netral kebiruan agar tidak
           bertabrakan dengan keempat warna merek.                          */
        brand: {
          50: "#ecfdf5", 100: "#d1fae5", 200: "#a7f3d0", 300: "#6ee7b7",
          400: "#34d399", 500: "#10b981", 600: "#059669", 700: "#047857",
          800: "#065f46", 900: "#064e3b", 950: "#022c22",
        },
        sky: {
          50: "#eff9ff", 100: "#def3ff", 200: "#b6e9ff", 300: "#75daff",
          400: "#2cc3ff", 500: "#0aabf0", 600: "#0088cc", 700: "#086da5",
          800: "#0d5988", 900: "#114a70", 950: "#0a2f4a",
        },
        gold: {
          50: "#fdfaef", 100: "#faf2d3", 200: "#f4e3a1", 300: "#ecce6b",
          400: "#e4b63f", 500: "#d69e27", 600: "#b87d1d", 700: "#935c19",
          800: "#794a1c", 900: "#663e1c", 950: "#3b200b",
        },
        sun: {
          50: "#fefce8", 100: "#fef9c3", 200: "#fef08a", 300: "#fde047",
          400: "#facc15", 500: "#eab308", 600: "#ca8a04", 700: "#a16207",
          800: "#854d0e", 900: "#713f12", 950: "#422006",
        },
        ink: {
          50: "#f7f9fb", 100: "#eef2f6", 200: "#dde4ec", 300: "#c2cdd9",
          400: "#93a2b3", 500: "#64748b", 600: "#475569", 700: "#334155",
          800: "#1e293b", 900: "#101c2b", 950: "#060d16",
        },
        accent: { sky: "#0aabf0", gold: "#d69e27", sun: "#eab308", plant: "#10b981" },
      },
      boxShadow: {
        card: "0 1px 2px rgba(15,23,42,.06), 0 8px 24px -12px rgba(15,23,42,.12)",
        pop: "0 24px 60px -20px rgba(2,6,23,.45)",
        gold: "0 6px 20px -8px rgba(214,158,39,.55)",
        sky: "0 6px 20px -8px rgba(10,171,240,.5)",
      },
      backgroundImage: {
        /* gradien identitas: hijau → sky → gold */
        "brand-ribbon": "linear-gradient(100deg,#047857 0%,#059669 28%,#0aabf0 68%,#d69e27 100%)",
        "gold-sheen": "linear-gradient(135deg,#f4e3a1 0%,#e4b63f 45%,#b87d1d 100%)",
        "sky-veil": "linear-gradient(160deg,rgba(10,171,240,.14),rgba(16,185,129,.10) 55%,rgba(214,158,39,.10))",
      },
      keyframes: {
        "fade-in": { from: { opacity: "0" }, to: { opacity: "1" } },
        "slide-up": { from: { opacity: "0", transform: "translateY(10px)" }, to: { opacity: "1", transform: "translateY(0)" } },
        "slide-in": { from: { opacity: "0", transform: "translateX(18px)" }, to: { opacity: "1", transform: "translateX(0)" } },
        pop: { "0%": { transform: "scale(.96)", opacity: "0" }, "100%": { transform: "scale(1)", opacity: "1" } },
        shimmer: { "100%": { transform: "translateX(100%)" } },
      },
      animation: {
        "fade-in": "fade-in .18s ease-out",
        "slide-up": "slide-up .22s cubic-bezier(.2,.8,.2,1)",
        "slide-in": "slide-in .25s cubic-bezier(.2,.8,.2,1)",
        pop: "pop .18s ease-out",
      },
    },
  },
  plugins: [],
};
