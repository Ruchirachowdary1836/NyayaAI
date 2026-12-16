import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#fefce8",
          100: "#fef9c3",
          500: "#d97706",
          600: "#b45309",
          700: "#92400e",
        },
      },
    },
  },
  plugins: [],
};

export default config;
