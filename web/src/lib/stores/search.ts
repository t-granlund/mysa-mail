// Search Store - Reactive state for global email search
import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';
import * as searchApi from '$lib/api/endpoints/search';
import type {
	ClassifiedMessage,
	SearchQuery,
	SearchResult,
	SearchFacets,
	StorageBucket,
	OverlayTag
} from '$lib/types/api';

// =============================================================================
// TYPES
// =============================================================================

/** Sort options for search results */
export type SortOption = 'relevance' | 'newest' | 'oldest';

/** Search filter state */
export interface SearchFilters {
	buckets: StorageBucket[];
	tags: OverlayTag[];
	startDate: string | null;
	endDate: string | null;
	hasAttachments: boolean | null;
	isUnread: boolean | null;
	sender: string | null;
}

/** Recent search entry */
export interface RecentSearch {
	query: string;
	timestamp: number;
	resultCount?: number;
}

/** Search state shape */
export interface SearchState {
	query: string;
	results: ClassifiedMessage[];
	totalCount: number;
	executionTimeMs: number;
	isLoading: boolean;
	isLoadingMore: boolean;
	error: string | null;
	filters: SearchFilters;
	sortBy: SortOption;
	offset: number;
	limit: number;
	hasMore: boolean;
	recentSearches: RecentSearch[];
	facets: SearchFacets | null;
	isFocused: boolean;
}

// =============================================================================
// CONSTANTS
// =============================================================================

const RECENT_SEARCHES_KEY = 'mysa-mail-recent-searches';
const MAX_RECENT_SEARCHES = 10;
const DEFAULT_LIMIT = 20;

const emptyFilters: SearchFilters = {
	buckets: [],
	tags: [],
	startDate: null,
	endDate: null,
	hasAttachments: null,
	isUnread: null,
	sender: null
};

const initialState: SearchState = {
	query: '',
	results: [],
	totalCount: 0,
	executionTimeMs: 0,
	isLoading: false,
	isLoadingMore: false,
	error: null,
	filters: { ...emptyFilters },
	sortBy: 'relevance',
	offset: 0,
	limit: DEFAULT_LIMIT,
	hasMore: false,
	recentSearches: [],
	facets: null,
	isFocused: false
};

// =============================================================================
// HELPER FUNCTIONS
// =============================================================================

/** Load recent searches from localStorage */
function loadRecentSearches(): RecentSearch[] {
	if (!browser) return [];
	try {
		const stored = localStorage.getItem(RECENT_SEARCHES_KEY);
		return stored ? JSON.parse(stored) : [];
	} catch {
		return [];
	}
}

/** Save recent searches to localStorage */
function saveRecentSearches(searches: RecentSearch[]): void {
	if (!browser) return;
	try {
		localStorage.setItem(RECENT_SEARCHES_KEY, JSON.stringify(searches));
	} catch {
		// Ignore storage errors
	}
}

/** Build SearchQuery from state */
function buildSearchQuery(state: SearchState): SearchQuery {
	const query: SearchQuery = {
		q: state.query,
		limit: state.limit,
		offset: state.offset
	};

	// Add filters
	if (state.filters.buckets.length === 1) {
		query.bucket = state.filters.buckets[0];
	}
	if (state.filters.tags.length > 0) {
		query.tags = state.filters.tags;
	}
	if (state.filters.startDate) {
		query.startDate = state.filters.startDate;
	}
	if (state.filters.endDate) {
		query.endDate = state.filters.endDate;
	}
	if (state.filters.hasAttachments !== null) {
		query.hasAttachments = state.filters.hasAttachments;
	}
	if (state.filters.isUnread !== null) {
		query.isRead = !state.filters.isUnread;
	}
	if (state.filters.sender) {
		query.from = state.filters.sender;
	}

	return query;
}

// =============================================================================
// STORE CREATION
// =============================================================================

function createSearchStore() {
	const { subscribe, set, update } = writable<SearchState>({
		...initialState,
		recentSearches: loadRecentSearches()
	});

	return {
		subscribe,

		/** Perform a search with current query and filters */
		async search(newQuery?: string) {
			const state = get({ subscribe });
			const query = newQuery !== undefined ? newQuery : state.query;

			// Don't search if query is empty and no filters
			const hasFilters = 
				state.filters.buckets.length > 0 ||
				state.filters.tags.length > 0 ||
				state.filters.startDate ||
				state.filters.endDate ||
				state.filters.hasAttachments !== null ||
				state.filters.isUnread !== null ||
				state.filters.sender;

			if (!query.trim() && !hasFilters) {
				update((s) => ({
					...s,
					query: '',
					results: [],
					totalCount: 0,
					executionTimeMs: 0,
					hasMore: false,
					error: null
				}));
				return;
			}

			update((s) => ({
				...s,
				query,
				isLoading: true,
				error: null,
				offset: 0
			}));

			try {
				const searchState = get({ subscribe });
				const searchQuery = buildSearchQuery(searchState);
				const result: SearchResult = await searchApi.advancedSearch(searchQuery);

				update((s) => ({
					...s,
					results: result.messages,
					totalCount: result.totalCount,
					executionTimeMs: result.executionTimeMs,
					hasMore: result.messages.length >= s.limit,
					isLoading: false
				}));

				// Add to recent searches if query was provided
				if (query.trim()) {
					this.addRecentSearch(query, result.totalCount);
				}

				// Fetch facets in background
				this.loadFacets(query);
			} catch (error) {
				update((s) => ({
					...s,
					isLoading: false,
					error: error instanceof Error ? error.message : 'Search failed'
				}));
			}
		},

		/** Load more results (pagination) */
		async loadMore() {
			const state = get({ subscribe });
			if (!state.hasMore || state.isLoadingMore) return;

			update((s) => ({
				...s,
				isLoadingMore: true,
				offset: s.offset + s.limit
			}));

			try {
				const searchState = get({ subscribe });
				const searchQuery = buildSearchQuery(searchState);
				const result: SearchResult = await searchApi.advancedSearch(searchQuery);

				update((s) => ({
					...s,
					results: [...s.results, ...result.messages],
					hasMore: result.messages.length >= s.limit,
					isLoadingMore: false
				}));
			} catch (error) {
				update((s) => ({
					...s,
					isLoadingMore: false,
					error: error instanceof Error ? error.message : 'Failed to load more'
				}));
			}
		},

		/** Load search facets */
		async loadFacets(query: string) {
			if (!query.trim()) return;

			try {
				const facets = await searchApi.getSearchFacets(query);
				update((s) => ({ ...s, facets }));
			} catch {
				// Silently ignore facet loading errors
			}
		},

		/** Set the search query without executing */
		setQuery(query: string) {
			update((s) => ({ ...s, query }));
		},

		/** Set sort option and re-search */
		async setSortBy(sortBy: SortOption) {
			update((s) => ({ ...s, sortBy }));
			await this.search();
		},

		/** Set a single filter */
		setFilter<K extends keyof SearchFilters>(key: K, value: SearchFilters[K]) {
			update((s) => ({
				...s,
				filters: { ...s.filters, [key]: value }
			}));
		},

		/** Toggle a bucket filter */
		toggleBucketFilter(bucket: StorageBucket) {
			update((s) => {
				const buckets = s.filters.buckets.includes(bucket)
					? s.filters.buckets.filter((b) => b !== bucket)
					: [...s.filters.buckets, bucket];
				return { ...s, filters: { ...s.filters, buckets } };
			});
		},

		/** Toggle a tag filter */
		toggleTagFilter(tag: OverlayTag) {
			update((s) => {
				const tags = s.filters.tags.includes(tag)
					? s.filters.tags.filter((t) => t !== tag)
					: [...s.filters.tags, tag];
				return { ...s, filters: { ...s.filters, tags } };
			});
		},

		/** Remove a specific filter */
		removeFilter(filterType: keyof SearchFilters, value?: string) {
			update((s) => {
				const filters = { ...s.filters };

				switch (filterType) {
					case 'buckets':
						if (value) {
							filters.buckets = filters.buckets.filter((b) => b !== value);
						} else {
							filters.buckets = [];
						}
						break;
					case 'tags':
						if (value) {
							filters.tags = filters.tags.filter((t) => t !== value);
						} else {
							filters.tags = [];
						}
						break;
					case 'startDate':
						filters.startDate = null;
						break;
					case 'endDate':
						filters.endDate = null;
						break;
					case 'hasAttachments':
						filters.hasAttachments = null;
						break;
					case 'isUnread':
						filters.isUnread = null;
						break;
					case 'sender':
						filters.sender = null;
						break;
				}

				return { ...s, filters };
			});
		},

		/** Clear all filters */
		clearFilters() {
			update((s) => ({ ...s, filters: { ...emptyFilters } }));
		},

		/** Apply filters and re-search */
		async applyFilters() {
			await this.search();
		},

		/** Add a recent search */
		addRecentSearch(query: string, resultCount?: number) {
			update((s) => {
				// Remove duplicate if exists
				const filtered = s.recentSearches.filter(
					(r) => r.query.toLowerCase() !== query.toLowerCase()
				);

				// Add new search at the beginning
				const newSearches: RecentSearch[] = [
					{ query, timestamp: Date.now(), resultCount },
					...filtered
				].slice(0, MAX_RECENT_SEARCHES);

				// Persist to localStorage
				saveRecentSearches(newSearches);

				return { ...s, recentSearches: newSearches };
			});
		},

		/** Remove a recent search */
		removeRecentSearch(query: string) {
			update((s) => {
				const newSearches = s.recentSearches.filter(
					(r) => r.query !== query
				);
				saveRecentSearches(newSearches);
				return { ...s, recentSearches: newSearches };
			});
		},

		/** Clear all recent searches */
		clearRecentSearches() {
			update((s) => {
				saveRecentSearches([]);
				return { ...s, recentSearches: [] };
			});
		},

		/** Set focus state */
		setFocused(focused: boolean) {
			update((s) => ({ ...s, isFocused: focused }));
		},

		/** Clear search results but keep query */
		clearResults() {
			update((s) => ({
				...s,
				results: [],
				totalCount: 0,
				executionTimeMs: 0,
				hasMore: false
			}));
		},

		/** Reset entire search state */
		reset() {
			const recentSearches = loadRecentSearches();
			set({ ...initialState, recentSearches });
		}
	};
}

export const searchStore = createSearchStore();

// =============================================================================
// DERIVED STORES
// =============================================================================

export const searchQuery = derived(searchStore, ($s) => $s.query);
export const searchResults = derived(searchStore, ($s) => $s.results);
export const searchTotalCount = derived(searchStore, ($s) => $s.totalCount);
export const searchExecutionTime = derived(searchStore, ($s) => $s.executionTimeMs);
export const searchIsLoading = derived(searchStore, ($s) => $s.isLoading);
export const searchIsLoadingMore = derived(searchStore, ($s) => $s.isLoadingMore);
export const searchError = derived(searchStore, ($s) => $s.error);
export const searchFilters = derived(searchStore, ($s) => $s.filters);
export const searchSortBy = derived(searchStore, ($s) => $s.sortBy);
export const searchHasMore = derived(searchStore, ($s) => $s.hasMore);
export const recentSearches = derived(searchStore, ($s) => $s.recentSearches);
export const searchFacets = derived(searchStore, ($s) => $s.facets);
export const searchIsFocused = derived(searchStore, ($s) => $s.isFocused);

/** Check if any filters are active */
export const hasActiveFilters = derived(searchStore, ($s) => {
	const f = $s.filters;
	return (
		f.buckets.length > 0 ||
		f.tags.length > 0 ||
		f.startDate !== null ||
		f.endDate !== null ||
		f.hasAttachments !== null ||
		f.isUnread !== null ||
		f.sender !== null
	);
});

/** Get active filter count */
export const activeFilterCount = derived(searchStore, ($s) => {
	const f = $s.filters;
	let count = 0;
	count += f.buckets.length;
	count += f.tags.length;
	if (f.startDate) count++;
	if (f.endDate) count++;
	if (f.hasAttachments !== null) count++;
	if (f.isUnread !== null) count++;
	if (f.sender) count++;
	return count;
});
