/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{html,js,svelte,ts}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // ============================================
        // MYSA MAIL BRAND PALETTE - Spa-like calm
        // ============================================
        
        // Primary - Sage Green (calming, nature-inspired)
        'sage': {
          50: '#f6f7f6',
          100: '#e3e7e4',
          200: '#c7d0c9',
          300: '#a3b1a7',
          400: '#7c9a8e', // PRIMARY
          500: '#5d7d6f',
          600: '#496459',
          700: '#3b5148',
          800: '#32433c',
          900: '#2b3833',
          950: '#151d19',
        },
        
        // Secondary - Warm Cream (cozy backgrounds)
        'cream': {
          50: '#fdfcfa',
          100: '#f9f7f2', // PRIMARY (light mode bg)
          200: '#f5f2eb',
          300: '#ebe5d8',
          400: '#ddd3bf',
          500: '#c9baa0',
          600: '#b49f82',
          700: '#9a8268',
          800: '#7f6b57',
          900: '#695949',
        },
        
        // Accent - Soft Coral (warmth without aggression)
        'coral': {
          50: '#fdf5f3',
          100: '#fce8e4',
          200: '#fbd5cd',
          300: '#f6b8ab',
          400: '#e8a598', // PRIMARY
          500: '#d67d6c',
          600: '#c15f4e', // Error
          700: '#a14c3d',
          800: '#864236',
          900: '#713c33',
        },
        
        // Light mode backgrounds (cream-based)
        surface: {
          DEFAULT: '#FFFFFF',
          secondary: '#f9f7f2', // cream-100
          tertiary: '#f5f2eb',  // cream-200
          hover: '#ebe5d8',     // cream-300
          border: '#ddd3bf',    // cream-400
        },
        // Dark mode backgrounds (sage-based)
        dark: {
          surface: {
            DEFAULT: '#151d19', // sage-950
            secondary: '#1c2621',
            tertiary: '#2b3833', // sage-900
            hover: '#32433c',    // sage-800
            border: '#3b5148',   // sage-700
          },
        },
        // Text colors
        ink: {
          DEFAULT: '#2b3833',   // sage-900 (warm dark)
          secondary: '#496459', // sage-600
          muted: '#7c9a8e',     // sage-400
          inverse: '#f9f7f2',   // cream-100
        },
        // Primary accent (sage-based)
        accent: {
          DEFAULT: '#7c9a8e',   // sage-400 (primary action)
          hover: '#5d7d6f',     // sage-500
          subtle: '#e3e7e4',    // sage-100
        },
        // Semantic colors (using sage/coral)
        semantic: {
          success: '#5d7d6f',         // sage-500
          'success-subtle': '#e3e7e4', // sage-100
          warning: '#e8a598',         // coral-400
          'warning-subtle': '#fce8e4', // coral-100
          danger: '#c15f4e',          // coral-600
          'danger-subtle': '#fbd5cd', // coral-200
          info: '#7c9a8e',            // sage-400
          'info-subtle': '#e3e7e4',   // sage-100
        },
        // Bucket colors (muted, calming)
        bucket: {
          primary: '#6366F1',    // HTT Brands - Indigo
          secondary: '#8B5CF6',  // Frenchies - Violet
          tertiary: '#A855F7',   // Lash Lounge - Purple
          quaternary: '#14B8A6', // Bishops - Teal
          automation: '#7c9a8e', // Automations - Sage
          receipts: '#5d7d6f',   // Receipts - Sage-500
        },
      },
      fontFamily: {
        sans: [
          'Inter',
          '-apple-system',
          'BlinkMacSystemFont',
          'SF Pro Display',
          'system-ui',
          'sans-serif',
        ],
        mono: ['JetBrains Mono', 'SF Mono', 'ui-monospace', 'monospace'],
      },
      fontSize: {
        // Custom type scale matching design system
        'display': ['2.25rem', { lineHeight: '2.75rem', letterSpacing: '-0.025em', fontWeight: '600' }],
        'title': ['1.5rem', { lineHeight: '2rem', letterSpacing: '-0.02em', fontWeight: '600' }],
        'headline': ['1.125rem', { lineHeight: '1.75rem', letterSpacing: '-0.015em', fontWeight: '500' }],
        'body': ['0.9375rem', { lineHeight: '1.5rem', letterSpacing: '0', fontWeight: '400' }],
        'caption': ['0.8125rem', { lineHeight: '1.25rem', letterSpacing: '0.01em', fontWeight: '400' }],
        'overline': ['0.6875rem', { lineHeight: '1rem', letterSpacing: '0.05em', fontWeight: '500' }],
      },
      spacing: {
        '4.5': '1.125rem',  // 18px
        '13': '3.25rem',    // 52px
        '15': '3.75rem',    // 60px
        '18': '4.5rem',     // 72px
        '22': '5.5rem',     // 88px
      },
      borderRadius: {
        'subtle': '4px',
        'DEFAULT': '6px',
        'md': '8px',
        // Keep some larger ones for specific use cases
        'lg': '12px',
        'xl': '16px',
      },
      boxShadow: {
        // Barely perceptible shadows
        'elevation-1': '0 1px 2px rgba(0, 0, 0, 0.03)',
        'elevation-2': '0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03)',
        'elevation-3': '0 10px 15px -3px rgba(0, 0, 0, 0.05), 0 4px 6px -2px rgba(0, 0, 0, 0.03)',
        // Dark mode - even subtler, rely on borders
        'dark-elevation-1': '0 1px 2px rgba(0, 0, 0, 0.2)',
        'dark-elevation-2': '0 4px 6px -1px rgba(0, 0, 0, 0.3)',
        'dark-elevation-3': '0 10px 15px -3px rgba(0, 0, 0, 0.4)',
      },
      transitionTimingFunction: {
        'smooth': 'cubic-bezier(0.4, 0, 0.2, 1)',
      },
      transitionDuration: {
        '150': '150ms',
        '200': '200ms',
        '250': '250ms',
      },
      animation: {
        'fade-in': 'fadeIn 200ms cubic-bezier(0.4, 0, 0.2, 1)',
        'slide-up': 'slideUp 200ms cubic-bezier(0.4, 0, 0.2, 1)',
        'scale-in': 'scaleIn 150ms cubic-bezier(0.4, 0, 0.2, 1)',
      },
      keyframes: {
        fadeIn: {
          from: { opacity: '0' },
          to: { opacity: '1' },
        },
        slideUp: {
          from: { opacity: '0', transform: 'translateY(4px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        scaleIn: {
          from: { opacity: '0', transform: 'scale(0.98)' },
          to: { opacity: '1', transform: 'scale(1)' },
        },
      },
    },
  },
  plugins: [],
};
