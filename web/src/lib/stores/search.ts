/**
 * Search Store
 * 
 * Manages search state and results.
 */

import { writable, derived } from 'svelte/store';

export interface SearchResult {
	id: string;
	type: 'message' | 'group' | 'contact';
	title: string;
	subtitle?: string;
	score: number;
}

interface SearchState {
	query: string;
	results: SearchResult[];
	loading: boolean;
	isOpen: boolean;
	recentQueries: string[];
}

function createSearchStore() {
	const { subscribe, set, update } = writable<SearchState>({
		query: '',
		results: [],
		loading: false,
		isOpen: false,
		recentQueries: []
	});

	return {
		subscribe,
		setQuery: (query: string) => update(s => ({ ...s, query })),
		setResults: (results: SearchResult[]) => update(s => ({ ...s, results, loading: false })),
		setLoading: (loading: boolean) => update(s => ({ ...s, loading })),
		open: () => update(s => ({ ...s, isOpen: true })),
		close: () => update(s => ({ ...s, isOpen: false, query: '', results: [] })),
		addRecentQuery: (query: string) => update(s => ({
			...s,
			recentQueries: [query, ...s.recentQueries.filter(q => q !== query)].slice(0, 10)
		})),
		clearRecentQueries: () => update(s => ({ ...s, recentQueries: [] })),
		clear: () => set({ query: '', results: [], loading: false, isOpen: false, recentQueries: [] })
	};
}

export const searchStore = createSearchStore();

// Derived stores
export const searchResults = derived(searchStore, $s => $s.results);
export const searchLoading = derived(searchStore, $s => $s.loading);
export const isSearchOpen = derived(searchStore, $s => $s.isOpen);
export const searchQuery = derived(searchStore, $s => $s.query);
