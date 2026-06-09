import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        argentina: {
          sky: "#74ACDF",
          blue: "#002776",
          gold: "#F6B40E",
        },
      },
    },
  },
  plugins: [],
};

export default config;
