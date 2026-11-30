/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'Noto Sans Devanagari', 'system-ui', 'sans-serif'],
      },
      colors: {
        civic: {
          navy: '#0f1c32',
          slate: '#172845',
          teal: '#0d9488',
          amber: '#d97706',
        },
      },
    },
  },
  plugins: [],
}
