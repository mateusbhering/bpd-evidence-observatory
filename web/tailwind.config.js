/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ivory: '#FAF8F5',
        stoneSoft: '#F2EFE9',
        paper: '#FFFDF9',
        ink: '#1C2526',
        slateMuted: '#556266',
        sage: {
          DEFAULT: '#1F6F68',
          dark: '#16534E',
          light: '#E7F2F0',
          muted: '#68A89D',
        },
        terracotta: {
          DEFAULT: '#D97742',
          light: '#FBF0E9',
          muted: '#DFB08A',
        },
        sand: {
          DEFAULT: '#C9C3B8',
          hairline: '#E5E0D8',
        },
      },
      fontFamily: {
        serif: ['"Fraunces"', 'Georgia', 'serif'],
        sans: ['"Plus Jakarta Sans"', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        editorial: '0 1px 2px rgba(28, 37, 38, 0.04), 0 8px 24px -12px rgba(28, 37, 38, 0.06)',
        editorialHover: '0 2px 6px rgba(28, 37, 38, 0.06), 0 14px 32px -14px rgba(31, 111, 104, 0.12)',
      },
    },
  },
  plugins: [],
};
