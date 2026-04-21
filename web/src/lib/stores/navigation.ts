/**
 * Navigation Store
 * 
 * Manages navigation state and page titles.
 */

import { writable, derived } from 'svelte/store';
import { browser } from '$app/environment';

interface NavigationState {
	currentRoute: string;
	pageTitle: string;
	isMenuOpen: boolean;
	scrollPosition: number;
}

function createNavigationStore() {
	const { subscribe, set, update } = writable<NavigationState>({
		currentRoute: '/',
		pageTitle: 'Dashboard',
		isMenuOpen: false,
		scrollPosition: 0
	});

	return {
		subscribe,
		setRoute: (route: string) => update(s => ({ ...s, currentRoute: route })),
		setPageTitle: (title: string) => {
			update(s => ({ ...s, pageTitle: title }));
			if (browser) {
				document.title = `${title} | Mysa Mail`;
			}
		},
		toggleMenu: () => update(s => ({ ...s, isMenuOpen: !s.isMenuOpen })),
		setMenuOpen: (open: boolean) => update(s => ({ ...s, isMenuOpen: open })),
		setScrollPosition: (pos: number) => update(s => ({ ...s, scrollPosition: pos }))
	};
}

export const navigationStore = createNavigationStore();

// Derived store for checking if mobile menu should be shown
export const isMenuOpen = derived(navigationStore, $nav => $nav.isMenuOpen);

// Is mobile check
export const isMobile = writable(false);

if (browser) {
	const mediaQuery = window.matchMedia('(max-width: 768px)');
	isMobile.set(mediaQuery.matches);
	mediaQuery.addEventListener('change', (e) => {
		isMobile.set(e.matches);
	});
}
