import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        primary: {
          50: "#f0f4ff",
          100: "#dbe4ff",
          200: "#bac8ff",
          300: "#91a7ff",
          400: "#748ffc",
          500: "#5c7cfa",
          600: "#4c6ef5",
          700: "#4263eb",
          800: "#3b5bdb",
          900: "#364fc7",
        },
        aurora: {
          purple: "#7c3aed",
          blue: "#3b82f6",
          cyan: "#06b6d4",
          green: "#10b981",
          pink: "#ec4899",
        },
      },
      backgroundImage: {
        "aurora-gradient": "linear-gradient(135deg, #7c3aed 0%, #3b82f6 50%, #06b6d4 100%)",
        "aurora-gradient-soft": "linear-gradient(135deg, #ede9fe 0%, #dbeafe 50%, #cffafe 100%)",
      },
    },
  },
  plugins: [],
};

export default config;
