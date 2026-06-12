/**
 * Navigation Store
 *
 * Manages app-shell navigation state: page title, responsive sidebar,
 * command palette, and scroll position.
 */

import { browser } from '$app/environment';
import { derived, writable } from 'svelte/store';

interface NavigationState {
	currentRoute: string;
	pageTitle: string;
	sidebarCollapsed: boolean;
	sidebarOpen: boolean;
	commandPaletteOpen: boolean;
	isMobile: boolean;
	isTablet: boolean;
	scrollPosition: number;
}

function viewportState(width: number): Pick<NavigationState, 'isMobile' | 'isTablet'> {
	return {
		isMobile: width < 768,
		isTablet: width >= 768 && width < 1024
	};
}

const initialViewport = browser
	? viewportState(window.innerWidth)
	: { isMobile: false, isTablet: false };

function createNavigationStore() {
	const { subscribe, update } = writable<NavigationState>({
		currentRoute: '/',
		pageTitle: 'Dashboard',
		sidebarCollapsed: false,
		sidebarOpen: false,
		commandPaletteOpen: false,
		...initialViewport,
		scrollPosition: 0
	});

	return {
		subscribe,
		setRoute: (route: string) => update((s) => ({ ...s, currentRoute: route })),
		setPageTitle: (title: string) => {
			update((s) => ({ ...s, pageTitle: title }));
			if (browser) document.title = `${title} | Mysa Mail`;
		},
		toggleSidebar: () => update((s) => ({ ...s, sidebarCollapsed: !s.sidebarCollapsed })),
		openSidebar: () => update((s) => ({ ...s, sidebarOpen: true })),
		closeSidebar: () => update((s) => ({ ...s, sidebarOpen: false })),
		toggleSidebarMobile: () => update((s) => ({ ...s, sidebarOpen: !s.sidebarOpen })),
		toggleMenu: () => update((s) => ({ ...s, sidebarOpen: !s.sidebarOpen })),
		openCommandPalette: () => update((s) => ({ ...s, commandPaletteOpen: true })),
		closeCommandPalette: () => update((s) => ({ ...s, commandPaletteOpen: false })),
		toggleCommandPalette: () =>
			update((s) => ({ ...s, commandPaletteOpen: !s.commandPaletteOpen })),
		updateScreenSize: (width: number) => update((s) => ({ ...s, ...viewportState(width) })),
		setScrollPosition: (pos: number) => update((s) => ({ ...s, scrollPosition: pos }))
	};
}

export const navigationStore = createNavigationStore();

export const pageTitle = derived(navigationStore, ($nav) => $nav.pageTitle);
export const sidebarCollapsed = derived(navigationStore, ($nav) => $nav.sidebarCollapsed);
export const sidebarOpen = derived(navigationStore, ($nav) => $nav.sidebarOpen);
export const commandPaletteOpen = derived(navigationStore, ($nav) => $nav.commandPaletteOpen);
export const isMobile = derived(navigationStore, ($nav) => $nav.isMobile);
export const isTablet = derived(navigationStore, ($nav) => $nav.isTablet);
export const isDesktop = derived(navigationStore, ($nav) => !$nav.isMobile && !$nav.isTablet);

// Backward-compatible alias used by a few older components.
export const isMenuOpen = sidebarOpen;

if (browser) {
	const handleResize = () => navigationStore.updateScreenSize(window.innerWidth);
	window.addEventListener('resize', handleResize);
}
