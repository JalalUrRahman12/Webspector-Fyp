/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
        heading: ['Space Grotesk', 'Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        accent: {
          DEFAULT: '#6366F1',
          secondary: '#8B5CF6',
          glow: 'rgba(99,102,241,0.3)',
        },
        surface: {
          DEFAULT: '#000000',
          secondary: '#0A0A0A',
          card: 'rgba(255,255,255,0.03)',
        },
        border: 'rgba(255,255,255,0.08)',
      },
      animation: {
        'float':       'float 3s ease-in-out infinite',
        'pulse-ring':  'pulse-ring 2s ease-out infinite',
        'slide-up':    'slide-up 0.5s ease both',
        'fade-in':     'fade-in 0.3s ease both',
        'shimmer':     'shimmer 1.5s infinite',
      },
      backdropBlur: {
        glass: '20px',
      },
    },
  },
  plugins: [],
}
