import type { Config } from "tailwindcss";

/**
 * Design tokens.
 *
 * `brand` is a deep forest green — calm, editorial, trustworthy.
 * `accent` is a citrus lime — the "pulse", used sparingly for energy.
 * Neutrals lean warm (stone/paper) rather than cold slate.
 */
const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#f2f7f4",
          100: "#e2efe8",
          200: "#c6ddd0",
          300: "#9cc4ad",
          400: "#6ea689",
          500: "#4a886b",
          600: "#2f6f56",
          700: "#265a47",
          800: "#20493a",
          900: "#1b3c31",
          950: "#0f241d",
        },
        accent: {
          50: "#fbfce9",
          100: "#f5f8c9",
          200: "#ebf197",
          300: "#dce85a",
          400: "#cddb2f",
          500: "#b4c41a",
          600: "#8d9c12",
          700: "#6a7712",
          800: "#555e16",
          900: "#485017",
        },
        paper: {
          DEFAULT: "#faf9f6",
          warm: "#f6f4ef",
          ink: "#1c1f1c",
        },
      },
      fontFamily: {
        sans: [
          '"DM Sans"',
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
        display: [
          '"Instrument Serif"',
          "Georgia",
          '"Times New Roman"',
          "serif",
        ],
      },
      boxShadow: {
        card: "0 1px 2px 0 rgb(28 31 28 / 0.03), 0 8px 24px -12px rgb(28 31 28 / 0.10)",
        "card-hover": "0 20px 40px -16px rgb(31 92 69 / 0.18)",
        glow: "0 10px 32px -10px rgb(47 111 86 / 0.35)",
        soft: "0 2px 8px -2px rgb(28 31 28 / 0.08)",
      },
      maxWidth: {
        content: "72rem",
      },
      borderRadius: {
        "2xl": "1rem",
        "3xl": "1.5rem",
      },
    },
  },
  plugins: [],
};

export default config;
