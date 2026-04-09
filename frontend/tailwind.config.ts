import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "#1a1a2e",
          light: "#16213e",
          card: "#0f3460",
          accent: "#e94560",
        },
      },
    },
  },
  plugins: [require("@tailwindcss/typography")],
};

export default config;
