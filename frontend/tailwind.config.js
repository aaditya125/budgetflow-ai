/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bf: {
          bg: "#060B14",
          sidebar: "#0A1220",
          card: "#0F1B2D",
          "card-hover": "#15253D",
          border: "#1C2E4A",
          accent: "#00DFA2",
          "accent-dim": "#00B884",
          cyan: "#22D3EE",
          secondary: "#3B82F6",
          indigo: "#6366F1",
          text: "#F8FAFC",
          muted: "#94A3B8",
          warn: "#F59E0B",
          danger: "#EF4444",
        },
      },
      fontFamily: {
        display: ["Space Grotesk", "Inter", "system-ui", "sans-serif"],
        sans: ["Inter", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
