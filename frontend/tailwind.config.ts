import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#f0f4ff",
          100: "#dde7ff",
          400: "#5a83fa",
          500: "#3b6ef8",
          600: "#2a5de8",
          700: "#1e4dd0",
        },
      },
    },
  },
  plugins: [],
};

export default config;
