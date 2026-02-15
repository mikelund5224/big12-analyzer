/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        surface: {
          900: '#0f1117',
          800: '#161822',
          700: '#1e2030',
          600: '#282a3a',
        },
        accent: '#3b82f6',
      },
    },
  },
  plugins: [],
}
