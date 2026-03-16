import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: "#f0f4ff", 100: "#dbe4ff", 200: "#bac8ff", 300: "#91a7ff",
          400: "#748ffc", 500: "#5c7cfa", 600: "#4c6ef5", 700: "#4263eb",
          800: "#3b5bdb", 900: "#364fc7",
        },
        aurora: {
          dark: "#111827", mid: "#374151", light: "#6b7280",
          green: "#10b981", pink: "#ec4899",
        },
      },
      backgroundImage: {
        "aurora-gradient": "linear-gradient(135deg, #111827 0%, #1f2937 50%, #374151 100%)",
        "aurora-gradient-soft": "linear-gradient(135deg, #f9fafb 0%, #f3f4f6 50%, #f0f1f3 100%)",
      },
    },
  },
  plugins: [],
};
export default config;
