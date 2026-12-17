import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          blue: "#5B44C6",
          "blue-dark": "#4632A8",
          "blue-soft": "#EEEBFF",
          navy: "#2E2172",
          coral: "#E255EA",
          "coral-dark": "#C438CC",
          "coral-soft": "#FCEBFF",
          cream: "#F7F7FC",
          "cream-dark": "#E6E4F4",
          green: "#52C072",
          "green-dark": "#389A56",
          "green-soft": "#EBF9EF",
          yellow: "#FBB03B",
          "yellow-dark": "#C97A10",
          "yellow-soft": "#FFF6EA",
          ink: "#1F1D36",
          muted: "#7A7894",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        heading: ["var(--font-nunito)", "var(--font-inter)", "system-ui", "sans-serif"],
        urdu: ["var(--font-urdu)", "Tahoma", "sans-serif"],
      },
      borderRadius: {
        xl: "1rem",
        "2xl": "1.25rem",
        "3xl": "1.5rem",
      },
      boxShadow: {
        soft: "0 10px 30px -10px rgba(91, 68, 198, 0.18), 0 2px 6px -1px rgba(31, 29, 54, 0.05)",
        card: "0 6px 20px -8px rgba(91, 68, 198, 0.12), 0 1px 3px rgba(31, 29, 54, 0.04)",
      },
    },
  },
  plugins: [],
};

export default config;
