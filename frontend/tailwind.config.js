/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: { 50: "#eef4ff", 100: "#dbe7ff", 500: "#2b5fd0", 600: "#2250b4",
                 700: "#1b3f8f", 900: "#132a5e" },
        ink: "#0f172a", muted: "#64748b",
      },
    },
  },
  plugins: [],
};
