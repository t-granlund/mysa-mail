/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{html,js,svelte,ts}'],
  darkMode: 'class',
  // Safelist ensures these custom brand color classes are always generated
  safelist: [
    // Nordic Sage - primary brand color
    'bg-nordic-sage',
    'bg-nordic-sage-100',
    'bg-nordic-sage-400',
    'bg-nordic-sage-500',
    'bg-nordic-sage-600',
    'bg-nordic-sage-700',
    'hover:bg-nordic-sage',
    'hover:bg-nordic-sage-500',
    'text-nordic-sage',
    'text-nordic-sage-400',
    'text-nordic-sage-500',
    'text-nordic-sage-600',
    'text-nordic-sage-700',
    'border-nordic-sage',
    'ring-nordic-sage',
    'focus-visible:ring-nordic-sage',
    'dark:bg-nordic-sage',
    'dark:hover:bg-nordic-sage-500',
    // Accent Blue (primary buttons) - CRITICAL FOR VISIBILITY
    'bg-accent-blue',
    'bg-accent-blue/90',
    'bg-accent-blue/80',
    'bg-accent-blue/10',
    'text-accent-blue',
    'hover:bg-accent-blue',
    'hover:bg-accent-blue/90',
    'border-accent-blue',
    'ring-accent-blue',
    'focus-visible:ring-accent-blue',
    // Accent Red (danger buttons) - CRITICAL FOR VISIBILITY
    'bg-accent-red',
    'bg-accent-red/90',
    'bg-accent-red/80',
    'bg-accent-red/10',
    'bg-accent-red/20',
    'text-accent-red',
    'hover:bg-accent-red',
    'hover:bg-accent-red/90',
    'border-accent-red',
    // Accent Yellow (warnings)
    'bg-accent-yellow',
    'bg-accent-yellow/10',
    'bg-accent-yellow/30',
    'text-accent-yellow',
    'border-accent-yellow',
    'border-accent-yellow/30',
    // Text semantic colors
    'text-text-primary',
    'text-text-secondary', 
    'text-text-muted',
    'dark:text-dark-text-primary',
    'dark:text-dark-text-secondary',
    'dark:text-dark-text-muted',
    // Background semantic colors
    'bg-bg-primary',
    'bg-bg-secondary',
    'bg-bg-tertiary',
    'hover:bg-bg-secondary',
    'dark:bg-dark-surface-secondary',
    'dark:bg-dark-surface-tertiary',
    'dark:hover:bg-dark-surface-secondary',
    'dark:hover:bg-dark-surface-tertiary',
    // Border colors
    'border-bg-tertiary',
    'dark:border-dark-border',
  ],
  theme: {
    extend: {
      colors: {
        // ============================================
        // OFFICIAL MYSA MAIL BRAND COLORS
        // From: mysa_mail_brand_guide.md
        // ============================================
        
        // Nordic Sage - Primary brand color, buttons, active states
        'nordic-sage': {
          DEFAULT: '#8FA89B',
          50: '#f4f6f5',
          100: '#e6ebe8',
          200: '#cdd8d1',
          300: '#adbeb3',
          400: '#8FA89B', // PRIMARY
          500: '#6a8a79',
          600: '#546e61',
          700: '#455a50',
          800: '#3a4a43',
          900: '#323f39',
          950: '#1a211e',
        },
        
        // Spruce Deep - Wordmark, headings, primary text
        'spruce-deep': {
          DEFAULT: '#1A3A32',
          50: '#f2f7f5',
          100: '#e0ebe6',
          200: '#c3d7cf',
          300: '#9bbcb0',
          400: '#6f9b8c',
          500: '#507f70',
          600: '#3f655a',
          700: '#35534a',
          800: '#2d443d',
          900: '#1A3A32', // PRIMARY
          950: '#141f1b',
        },
        
        // Paper Cream - Background, canvas, page base
        'paper-cream': {
          DEFAULT: '#F7F5EF',
          50: '#fdfcfa',
          100: '#F7F5EF', // PRIMARY
          200: '#ede9dd',
          300: '#e0d9c8',
          400: '#cfc4ab',
          500: '#bfaf91',
          600: '#ab977a',
          700: '#937f66',
          800: '#796956',
          900: '#645748',
        },
        
        // Ember Coral - Accent, high-priority (USE SPARINGLY)
        'ember-coral': {
          DEFAULT: '#E68A73',
          50: '#fdf5f3',
          100: '#fce8e3',
          200: '#fbd4cb',
          300: '#f6b5a6',
          400: '#E68A73', // PRIMARY
          500: '#d4664d',
          600: '#c14d35',
          700: '#a13e2b',
          800: '#863627',
          900: '#703226',
        },
        
        // ============================================
        // SEMANTIC COLOR MAPPINGS
        // ============================================
        
        // Light mode surface colors (Paper Cream based)
        surface: {
          DEFAULT: '#FFFFFF',
          secondary: '#F7F5EF', // paper-cream-100
          tertiary: '#ede9dd',  // paper-cream-200
          hover: '#e0d9c8',     // paper-cream-300
          border: '#cfc4ab',    // paper-cream-400
        },
        
        // Dark mode surface colors (Spruce Deep based)
        dark: {
          surface: {
            DEFAULT: '#141f1b', // spruce-deep-950
            secondary: '#1A3A32', // spruce-deep-900
            tertiary: '#2d443d',  // spruce-deep-800
            hover: '#35534a',     // spruce-deep-700
            border: '#3f655a',    // spruce-deep-600
          },
        },
        
        // Text colors
        ink: {
          DEFAULT: '#1A3A32',   // spruce-deep (primary text)
          secondary: '#35534a', // spruce-deep-700
          muted: '#6f9b8c',     // spruce-deep-400
          inverse: '#F7F5EF',   // paper-cream (light text on dark)
        },
        
        // Primary accent (Nordic Sage based)
        accent: {
          DEFAULT: '#8FA89B',   // nordic-sage (primary action)
          hover: '#6a8a79',     // nordic-sage-500
          subtle: '#e6ebe8',    // nordic-sage-100
        },
        
        // Semantic colors
        semantic: {
          success: '#6a8a79',         // nordic-sage-500
          'success-subtle': '#e6ebe8', // nordic-sage-100
          warning: '#E68A73',         // ember-coral (use sparingly!)
          'warning-subtle': '#fce8e3', // ember-coral-100
          danger: '#c14d35',          // ember-coral-600
          'danger-subtle': '#fbd4cb', // ember-coral-200
          info: '#8FA89B',            // nordic-sage
          'info-subtle': '#e6ebe8',   // nordic-sage-100
        },
        
        // ============================================
        // BUTTON ACCENT COLORS (Critical for visibility!)
        // Maps legacy accent-blue/accent-red to brand colors
        // ============================================
        'accent-blue': {
          DEFAULT: '#6a8a79',   // nordic-sage-500 - primary action color
          hover: '#546e61',     // nordic-sage-600 - hover state
          50: '#f4f6f5',
          100: '#e6ebe8',
          200: '#cdd8d1',
          600: '#546e61',
          700: '#455a50',
        },
        'accent-red': {
          DEFAULT: '#c14d35',   // ember-coral-600 - danger/destructive color
          hover: '#a13e2b',     // ember-coral-700 - hover state
          50: '#fdf5f3',
          100: '#fce8e3',
          200: '#fbd4cb',
          600: '#c14d35',
          700: '#a13e2b',
        },
        'accent-yellow': {
          DEFAULT: '#E68A73',   // ember-coral - warning color
          hover: '#d4664d',     // ember-coral-500
          50: '#fdf5f3',
          100: '#fce8e3',
          200: '#fbd4cb',
        },
        
        // ============================================
        // TEXT & BACKGROUND SEMANTIC ALIASES
        // Used across modal and button components
        // ============================================
        'text-primary': '#1A3A32',     // spruce-deep - primary text
        'text-secondary': '#35534a',   // spruce-deep-700 - secondary text  
        'text-muted': '#6f9b8c',       // spruce-deep-400 - muted text
        'bg-primary': '#FFFFFF',       // white - primary background
        'bg-secondary': '#F7F5EF',     // paper-cream-100 - secondary bg
        'bg-tertiary': '#ede9dd',      // paper-cream-200 - tertiary bg
        
        // Dark mode text colors
        'dark-text-primary': '#F7F5EF',   // paper-cream - light text on dark
        'dark-text-secondary': '#cdd8d1', // nordic-sage-200 - secondary
        'dark-text-muted': '#9bbcb0',     // spruce-deep-300 - muted
        'dark-border': '#3f655a',         // spruce-deep-600 - borders
        'dark-surface-secondary': '#1A3A32', // spruce-deep-900
        'dark-surface-tertiary': '#2d443d',  // spruce-deep-800
        
        // Bucket colors (kept for categorization)
        bucket: {
          primary: '#6366F1',    // HTT Brands - Indigo
          secondary: '#8B5CF6',  // Frenchies - Violet
          tertiary: '#A855F7',   // Lash Lounge - Purple
          quaternary: '#14B8A6', // Bishops - Teal
          automation: '#8FA89B', // Automations - Nordic Sage
          receipts: '#6a8a79',   // Receipts - Nordic Sage-500
        },
      },
      fontFamily: {
        // Display font for wordmark/headings
        display: [
          'DM Serif Display',
          'Georgia',
          'Times New Roman',
          'serif',
        ],
        // UI font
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
        'display': ['2.25rem', { lineHeight: '2.75rem', letterSpacing: '-0.025em', fontWeight: '400' }],
        'title': ['1.5rem', { lineHeight: '2rem', letterSpacing: '-0.02em', fontWeight: '600' }],
        'headline': ['1.125rem', { lineHeight: '1.75rem', letterSpacing: '-0.015em', fontWeight: '500' }],
        'body': ['0.9375rem', { lineHeight: '1.5rem', letterSpacing: '0', fontWeight: '400' }],
        'caption': ['0.8125rem', { lineHeight: '1.25rem', letterSpacing: '0.01em', fontWeight: '400' }],
        'overline': ['0.6875rem', { lineHeight: '1rem', letterSpacing: '0.05em', fontWeight: '500' }],
      },
      spacing: {
        // 8pt spacing system
        '0.5': '0.125rem',  // 2px
        '1': '0.25rem',     // 4px
        '1.5': '0.375rem',  // 6px
        '2': '0.5rem',      // 8px
        '3': '0.75rem',     // 12px
        '4': '1rem',        // 16px
        '6': '1.5rem',      // 24px
        '8': '2rem',        // 32px
        '12': '3rem',       // 48px
        '16': '4rem',       // 64px
        // Additional useful spacing
        '4.5': '1.125rem',  // 18px
        '13': '3.25rem',    // 52px
        '15': '3.75rem',    // 60px
        '18': '4.5rem',     // 72px
        '22': '5.5rem',     // 88px
      },
      borderRadius: {
        // Brand guide: 10-12 for small UI, 16-20 for cards
        'sm': '10px',       // small UI elements
        'DEFAULT': '12px',  // standard UI
        'md': '12px',
        'lg': '16px',       // cards
        'xl': '20px',       // large cards/modals
        '2xl': '24px',
      },
      boxShadow: {
        // Barely perceptible shadows - calming aesthetic
        'elevation-1': '0 1px 2px rgba(26, 58, 50, 0.03)',
        'elevation-2': '0 4px 6px -1px rgba(26, 58, 50, 0.05), 0 2px 4px -1px rgba(26, 58, 50, 0.03)',
        'elevation-3': '0 10px 15px -3px rgba(26, 58, 50, 0.05), 0 4px 6px -2px rgba(26, 58, 50, 0.03)',
        // Dark mode - subtle, rely on borders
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
