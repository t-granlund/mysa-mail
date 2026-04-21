// Mysa Mail - Theme Store
// Manages light/dark/system theme preference with localStorage persistence

import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';

// Types
export type Theme = 'light' | 'dark' | 'system';
export type ResolvedTheme = 'light' | 'dark';

export interface ThemeState {
	theme: Theme;
	resolvedTheme: ResolvedTheme;
	systemPreference: ResolvedTheme;
}

// Constants
const STORAGE_KEY = 'mysa-mail-theme';
const DEFAULT_THEME: Theme = 'system';

// Helper to detect system preference
function getSystemPreference(): ResolvedTheme {
	if (!browser) return 'light';
	return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

// Helper to load from localStorage
function loadStoredTheme(): Theme {
	if (!browser) return DEFAULT_THEME;
	
	try {
		const stored = localStorage.getItem(STORAGE_KEY);
		if (stored && ['light', 'dark', 'system'].includes(stored)) {
			return stored as Theme;
		}
	} catch (e) {
		console.warn('[ThemeStore] Failed to load theme from localStorage:', e);
	}
	
	return DEFAULT_THEME;
}

// Helper to save to localStorage
function saveTheme(theme: Theme): void {
	if (!browser) return;
	
	try {
		localStorage.setItem(STORAGE_KEY, theme);
	} catch (e) {
		console.warn('[ThemeStore] Failed to save theme to localStorage:', e);
	}
}

// Helper to apply theme class to document
function applyThemeClass(resolvedTheme: ResolvedTheme): void {
	if (!browser) return;
	
	const root = document.documentElement;
	
	if (resolvedTheme === 'dark') {
		root.classList.add('dark');
	} else {
		root.classList.remove('dark');
	}
	
	// Update meta theme-color for mobile browsers
	const metaThemeColor = document.querySelector('meta[name="theme-color"]');
	if (metaThemeColor) {
		metaThemeColor.setAttribute('content', resolvedTheme === 'dark' ? '#0a0a0a' : '#fafafa');
	}
}

// Resolve theme based on preference
function resolveTheme(theme: Theme, systemPreference: ResolvedTheme): ResolvedTheme {
	if (theme === 'system') {
		return systemPreference;
	}
	return theme;
}

// Create the main theme store
function createThemeStore() {
	const initialSystemPreference = getSystemPreference();
	const initialTheme = loadStoredTheme();
	
	const store = writable<ThemeState>({
		theme: initialTheme,
		systemPreference: initialSystemPreference,
		resolvedTheme: resolveTheme(initialTheme, initialSystemPreference)
	});
	
	// Apply initial theme
	if (browser) {
		applyThemeClass(resolveTheme(initialTheme, initialSystemPreference));
	}
	
	// Listen for system preference changes
	if (browser) {
		const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
		
		const handleChange = (e: MediaQueryListEvent | MediaQueryList) => {
			const newSystemPreference: ResolvedTheme = e.matches ? 'dark' : 'light';
			
			store.update(state => {
				const newResolvedTheme = resolveTheme(state.theme, newSystemPreference);
				applyThemeClass(newResolvedTheme);
				
				return {
					...state,
					systemPreference: newSystemPreference,
					resolvedTheme: newResolvedTheme
				};
			});
		};
		
		// Modern browsers
		mediaQuery.addEventListener('change', handleChange);
	}
	
	return {
		subscribe: store.subscribe,
		
		/**
		 * Set the theme preference
		 */
		setTheme(theme: Theme): void {
			store.update(state => {
				const newResolvedTheme = resolveTheme(theme, state.systemPreference);
				
				saveTheme(theme);
				applyThemeClass(newResolvedTheme);
				
				return {
					...state,
					theme,
					resolvedTheme: newResolvedTheme
				};
			});
		},
		
		/**
		 * Toggle between light and dark (ignores system)
		 */
		toggleTheme(): void {
			const state = get(store);
			const newTheme: Theme = state.resolvedTheme === 'light' ? 'dark' : 'light';
			this.setTheme(newTheme);
		},
		
		/**
		 * Cycle through: light -> dark -> system -> light
		 */
		cycleTheme(): void {
			const state = get(store);
			let newTheme: Theme;
			
			switch (state.theme) {
				case 'light':
					newTheme = 'dark';
					break;
				case 'dark':
					newTheme = 'system';
					break;
				case 'system':
				default:
					newTheme = 'light';
					break;
			}
			
			this.setTheme(newTheme);
		},
		
		/**
		 * Initialize store on client (call in layout)
		 */
		initialize(): void {
			if (!browser) return;
			
			const state = get(store);
			applyThemeClass(state.resolvedTheme);
		}
	};
}

// Export the singleton store
export const themeStore = createThemeStore();

// Derived stores for convenience
export const theme = derived(themeStore, $state => $state.theme);
export const resolvedTheme = derived(themeStore, $state => $state.resolvedTheme);
export const isDark = derived(themeStore, $state => $state.resolvedTheme === 'dark');
export const isLight = derived(themeStore, $state => $state.resolvedTheme === 'light');
export const isSystemTheme = derived(themeStore, $state => $state.theme === 'system');
