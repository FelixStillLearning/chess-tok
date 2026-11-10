/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        chesstok: {
          bg: '#0a0a0c',
          card: '#121217',
          surface: '#1c1c24',
          accent: '#00f2fe',
          pink: '#fe0979',
          gold: '#ffd700',
          boardLight: '#eeeed2',
          boardDark: '#769656',
          boardDarkSquare: '#739552',
          boardLightSquare: '#ebecd0',
          brilliant: '#22d3ee',
          great: '#38bdf8',
          best: '#4ade80',
          excellent: '#86efac',
          inaccuracy: '#fde047',
          mistake: '#fb923c',
          blunder: '#f43f5e',
          miss: '#c084fc',
        }
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      animation: {
        'spin-slow': 'spin 5s linear infinite',
        'pulse-subtle': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'bounce-short': 'bounce 0.6s ease-in-out 1',
        'badge-pop': 'badgePop 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards',
      },
      keyframes: {
        badgePop: {
          '0%': { transform: 'scale(0.5) translateY(10px)', opacity: '0' },
          '100%': { transform: 'scale(1) translateY(0)', opacity: '1' },
        }
      }
    },
  },
  plugins: [],
}
