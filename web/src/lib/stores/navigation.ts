// Navigation Store - UI state for layout and navigation
import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';

/** Breakpoint definitions matching Tailwind */
export const BREAKPOINTS = {
	sm: 640,
	md: 768,
	lg: 1024,
	xl: 1280
} as const;

/** Navigation state shape */
export interface NavigationState {
	currentRoute: string;
	sidebarCollapsed: boolean;
	sidebarOpen: boolean; // For mobile overlay
	commandPaletteOpen: boolean;
	mobileMenuOpen: boolean;
	pageTitle: string;
	isMobile: boolean;
	isTablet: boolean;
	isDesktop: boolean;
	screenWidth: number;
}

const SIDEBAR_KEY = 'mysa-mail-sidebar-collapsed';

// Load initial sidebar state from localStorage
const getInitialSidebarState = (): boolean => {
	if (!browser) return false;
	const stored = localStorage.getItem(SIDEBAR_KEY);
	return stored === 'true';
};

// Get initial screen size state
const getInitialScreenState = (): { isMobile: boolean; isTablet: boolean; isDesktop: boolean; screenWidth: number } => {
	if (!browser) {
		return { isMobile: false, isTablet: false, isDesktop: true, screenWidth: 1280 };
	}
	const width = window.innerWidth;
	return {
		isMobile: width < BREAKPOINTS.md,
		isTablet: width >= BREAKPOINTS.md && width < BREAKPOINTS.lg,
		isDesktop: width >= BREAKPOINTS.lg,
		screenWidth: width
	};
};

const initialScreenState = getInitialScreenState();

const initialState: NavigationState = {
	currentRoute: '/',
	sidebarCollapsed: false, // Will be set on mount
	sidebarOpen: false, // Mobile sidebar overlay
	commandPaletteOpen: false,
	mobileMenuOpen: false,
	pageTitle: 'Dashboard',
	isMobile: initialScreenState.isMobile,
	isTablet: initialScreenState.isTablet,
	isDesktop: initialScreenState.isDesktop,
	screenWidth: initialScreenState.screenWidth
};

function createNavigationStore() {
	const { subscribe, set, update } = writable<NavigationState>(initialState);

	// Initialize from localStorage when in browser
	if (browser) {
		update((s) => ({ ...s, sidebarCollapsed: getInitialSidebarState() }));
	}

	return {
		subscribe,

		/** Set current route */
		setRoute(route: string) {
			update((s) => ({ ...s, currentRoute: route }));
		},

		/** Set page title */
		setPageTitle(title: string) {
			update((s) => ({ ...s, pageTitle: title }));
		},

		/** Toggle sidebar collapsed state */
		toggleSidebar() {
			update((s) => {
				const newState = !s.sidebarCollapsed;
				if (browser) {
					localStorage.setItem(SIDEBAR_KEY, String(newState));
				}
				return { ...s, sidebarCollapsed: newState };
			});
		},

		/** Set sidebar collapsed state */
		setSidebarCollapsed(collapsed: boolean) {
			update((s) => {
				if (browser) {
					localStorage.setItem(SIDEBAR_KEY, String(collapsed));
				}
				return { ...s, sidebarCollapsed: collapsed };
			});
		},

		/** Open command palette */
		openCommandPalette() {
			update((s) => ({ ...s, commandPaletteOpen: true }));
		},

		/** Close command palette */
		closeCommandPalette() {
			update((s) => ({ ...s, commandPaletteOpen: false }));
		},

		/** Toggle command palette */
		toggleCommandPalette() {
			update((s) => ({ ...s, commandPaletteOpen: !s.commandPaletteOpen }));
		},

		/** Toggle mobile menu */
		toggleMobileMenu() {
			update((s) => ({ ...s, mobileMenuOpen: !s.mobileMenuOpen }));
		},

		/** Close mobile menu */
		closeMobileMenu() {
			update((s) => ({ ...s, mobileMenuOpen: false }));
		},

		/** Open mobile sidebar */
		openSidebar() {
			update((s) => ({ ...s, sidebarOpen: true }));
		},

		/** Close mobile sidebar */
		closeSidebar() {
			update((s) => ({ ...s, sidebarOpen: false }));
		},

		/** Toggle mobile sidebar */
		toggleSidebarMobile() {
			update((s) => ({ ...s, sidebarOpen: !s.sidebarOpen }));
		},

		/** Update screen size */
		updateScreenSize(width: number) {
			update((s) => {
				const isMobile = width < BREAKPOINTS.md;
				const isTablet = width >= BREAKPOINTS.md && width < BREAKPOINTS.lg;
				const isDesktop = width >= BREAKPOINTS.lg;
				
				// Auto-close mobile sidebar when switching to desktop
				const sidebarOpen = isDesktop ? false : s.sidebarOpen;
				
				return {
					...s,
					isMobile,
					isTablet,
					isDesktop,
					screenWidth: width,
					sidebarOpen
				};
			});
		},

		/** Reset store */
		reset() {
			set(initialState);
		}
	};
}

export const navigationStore = createNavigationStore();

// Derived stores
export const currentRoute = derived(navigationStore, ($s) => $s.currentRoute);
export const sidebarCollapsed = derived(navigationStore, ($s) => $s.sidebarCollapsed);
export const sidebarOpen = derived(navigationStore, ($s) => $s.sidebarOpen);
export const commandPaletteOpen = derived(navigationStore, ($s) => $s.commandPaletteOpen);
export const mobileMenuOpen = derived(navigationStore, ($s) => $s.mobileMenuOpen);
export const pageTitle = derived(navigationStore, ($s) => $s.pageTitle);
export const isMobile = derived(navigationStore, ($s) => $s.isMobile);
export const isTablet = derived(navigationStore, ($s) => $s.isTablet);
export const isDesktop = derived(navigationStore, ($s) => $s.isDesktop);
export const screenWidth = derived(navigationStore, ($s) => $s.screenWidth);
