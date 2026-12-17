/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/ui/**/*.{html,js}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        skybrand: "#0EA5E9",
        navy: "#0C4A6E",
        paper: "#F5F9FC",
        ink: "#0F172A"
      },
      fontFamily: {
        sans: ["Inter", "Arial", "sans-serif"]
      }
    }
  },
  plugins: []
};
