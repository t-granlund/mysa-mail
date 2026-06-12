/**
 * Search Store
 *
 * Compatibility adapter for global command-palette search and the full
 * /search page. Keeps old simple exports while supporting filters, sorting,
 * paging, and no-crash behavior when backend/demo data is incomplete.
 */

import { derived, get, writable } from 'svelte/store';
import type { ClassifiedMessage, OverlayTag, SearchQuery, StorageBucket } from '$lib/types/api';

export type SortOption = 'relevance' | 'newest' | 'oldest';
export type SearchResult = ClassifiedMessage;

export interface SearchFilters {
	buckets: StorageBucket[];
	tags: OverlayTag[];
	sender: string | null;
	startDate: string | null;
	endDate: string | null;
	hasAttachments: boolean | null;
	isUnread: boolean | null;

	// Legacy aliases used by older components.
	from: string;
	query: string;
	dateRange: string;
	isRead: boolean | null;
}

export interface RecentSearch {
	query: string;
	timestamp?: string;
	resultCount?: number;
}

interface SearchState {
	query: string;
	results: ClassifiedMessage[];
	totalCount: number;
	executionTimeMs: number;
	loading: boolean;
	loadingMore: boolean;
	hasMore: boolean;
	isOpen: boolean;
	recentQueries: RecentSearch[];
	filters: SearchFilters;
	sortBy: SortOption;
	page: number;
	pageSize: number;
	error: string | null;
}

const DEFAULT_PAGE_SIZE = 20;

const defaultFilters: SearchFilters = {
	buckets: [],
	tags: [],
	sender: null,
	startDate: null,
	endDate: null,
	hasAttachments: null,
	isUnread: null,
	from: '',
	query: '',
	dateRange: 'all',
	isRead: null
};

const initialState: SearchState = {
	query: '',
	results: [],
	totalCount: 0,
	executionTimeMs: 0,
	loading: false,
	loadingMore: false,
	hasMore: false,
	isOpen: false,
	recentQueries: [],
	filters: { ...defaultFilters },
	sortBy: 'relevance',
	page: 0,
	pageSize: DEFAULT_PAGE_SIZE,
	error: null
};

function uniqueRecent(query: string, recent: RecentSearch[]): RecentSearch[] {
	const trimmed = query.trim();
	if (!trimmed) return recent;
	return [
		{ query: trimmed, timestamp: new Date().toISOString() },
		...recent.filter((item) => item.query !== trimmed)
	].slice(0, 10);
}

function sortMessages(messages: ClassifiedMessage[], sortBy: SortOption): ClassifiedMessage[] {
	if (sortBy === 'relevance') return messages;
	return [...messages].sort((a, b) => {
		const aTime = new Date(a.received_at ?? a.receivedDateTime ?? 0).getTime();
		const bTime = new Date(b.received_at ?? b.receivedDateTime ?? 0).getTime();
		return sortBy === 'newest' ? bTime - aTime : aTime - bTime;
	});
}

function toSearchQuery(state: SearchState, offset: number): SearchQuery {
	const { filters } = state;
	return {
		q: state.query,
		bucket: filters.buckets[0],
		tags: filters.tags.length ? filters.tags : undefined,
		from: (filters.sender ?? filters.from) || undefined,
		startDate: filters.startDate ?? undefined,
		endDate: filters.endDate ?? undefined,
		hasAttachments: filters.hasAttachments ?? undefined,
		isRead: filters.isUnread === null ? (filters.isRead ?? undefined) : !filters.isUnread,
		limit: state.pageSize,
		offset
	};
}

function createSearchStore() {
	const { subscribe, set, update } = writable<SearchState>(initialState);

	async function runSearch(query: string | undefined, append: boolean): Promise<void> {
		const before = get({ subscribe });
		const nextQuery = query ?? before.query;
		const nextPage = append ? before.page + 1 : 0;
		const offset = nextPage * before.pageSize;

		update((s) => ({
			...s,
			query: nextQuery,
			loading: !append,
			loadingMore: append,
			error: null,
			filters: { ...s.filters, query: nextQuery }
		}));

		const startedAt = performance.now();
		try {
			const { advancedSearch } = await import('$lib/api/endpoints/search');
			const latest = get({ subscribe });
			const response = await advancedSearch(toSearchQuery(latest, offset));
			const messages = sortMessages(response.messages ?? [], latest.sortBy);
			const totalCount = response.totalCount ?? messages.length;

			update((s) => ({
				...s,
				results: append ? [...s.results, ...messages] : messages,
				totalCount,
				executionTimeMs: response.executionTimeMs ?? Math.round(performance.now() - startedAt),
				loading: false,
				loadingMore: false,
				hasMore: offset + messages.length < totalCount,
				page: nextPage,
				recentQueries: uniqueRecent(nextQuery, s.recentQueries)
			}));
		} catch (error) {
			console.warn('[searchStore] Search failed; returning empty results', error);
			update((s) => ({
				...s,
				results: append ? s.results : [],
				totalCount: append ? s.totalCount : 0,
				executionTimeMs: Math.round(performance.now() - startedAt),
				loading: false,
				loadingMore: false,
				hasMore: false,
				error: error instanceof Error ? error.message : 'Search failed',
				recentQueries: uniqueRecent(nextQuery, s.recentQueries)
			}));
		}
	}

	function setFilter<K extends keyof SearchFilters>(key: K, value: SearchFilters[K]) {
		update((s) => {
			const filters = { ...s.filters, [key]: value };
			if (key === 'sender') filters.from = (value as string | null) ?? '';
			if (key === 'from') filters.sender = (value as string) || null;
			if (key === 'isUnread') filters.isRead = value === null ? null : !(value as boolean);
			if (key === 'isRead') filters.isUnread = value === null ? null : !(value as boolean);
			return { ...s, filters };
		});
	}

	function toggleListValue<T>(items: T[], value: T): T[] {
		return items.includes(value) ? items.filter((item) => item !== value) : [...items, value];
	}

	return {
		subscribe,
		setQuery: (query: string) => update((s) => ({ ...s, query, filters: { ...s.filters, query } })),
		setResults: (results: ClassifiedMessage[]) =>
			update((s) => ({ ...s, results, totalCount: results.length, loading: false })),
		setLoading: (loading: boolean) => update((s) => ({ ...s, loading })),
		open: () => update((s) => ({ ...s, isOpen: true })),
		close: () => update((s) => ({ ...s, isOpen: false })),
		search: (query?: string) => runSearch(query, false),
		loadMore: () => runSearch(undefined, true),
		clearResults: () =>
			update((s) => ({ ...s, results: [], totalCount: 0, hasMore: false, page: 0, error: null })),
		addRecentQuery: (query: string) =>
			update((s) => ({ ...s, recentQueries: uniqueRecent(query, s.recentQueries) })),
		removeRecentSearch: (query: string) =>
			update((s) => ({
				...s,
				recentQueries: s.recentQueries.filter((item) => item.query !== query)
			})),
		clearRecentSearches: () => update((s) => ({ ...s, recentQueries: [] })),
		setSortBy: (sortBy: SortOption) =>
			update((s) => ({ ...s, sortBy, results: sortMessages(s.results, sortBy) })),
		setFilter,
		toggleBucketFilter: (bucket: StorageBucket) =>
			update((s) => ({
				...s,
				filters: { ...s.filters, buckets: toggleListValue(s.filters.buckets, bucket) }
			})),
		toggleTagFilter: (tag: OverlayTag) =>
			update((s) => ({
				...s,
				filters: { ...s.filters, tags: toggleListValue(s.filters.tags, tag) }
			})),
		applyFilters: () => runSearch(undefined, false),
		removeFilter: (filterType: keyof SearchFilters | string, value?: string) => {
			update((s) => {
				const filters = { ...s.filters };
				if (filterType === 'buckets' && value) {
					filters.buckets = filters.buckets.filter((bucket) => bucket !== value);
				} else if (filterType === 'tags' && value) {
					filters.tags = filters.tags.filter((tag) => tag !== value);
				} else if (filterType in filters) {
					(filters as Record<string, unknown>)[filterType] = Array.isArray(
						(filters as Record<string, unknown>)[filterType]
					)
						? []
						: null;
				}
				filters.from = filters.sender ?? '';
				filters.isRead = filters.isUnread === null ? null : !filters.isUnread;
				return { ...s, filters };
			});
		},
		clearFilters: () => update((s) => ({ ...s, filters: { ...defaultFilters, query: s.query } })),
		clear: () => set(initialState)
	};
}

export const searchStore = createSearchStore();

export const searchResults = derived(searchStore, ($s) => $s.results);
export const searchLoading = derived(searchStore, ($s) => $s.loading);
export const searchIsLoading = searchLoading;
export const searchIsLoadingMore = derived(searchStore, ($s) => $s.loadingMore);
export const isSearchOpen = derived(searchStore, ($s) => $s.isOpen);
export const searchQuery = derived(searchStore, ($s) => $s.query);
export const searchTotalCount = derived(searchStore, ($s) => $s.totalCount);
export const searchExecutionTime = derived(searchStore, ($s) => $s.executionTimeMs);
export const searchFilters = derived(searchStore, ($s) => $s.filters);
export const searchSortBy = derived(searchStore, ($s) => $s.sortBy);
export const searchHasMore = derived(searchStore, ($s) => $s.hasMore);
export const recentSearches = derived(searchStore, ($s) => $s.recentQueries);
export const hasActiveFilters = derived(searchFilters, ($filters) =>
	Boolean(
		$filters.buckets.length ||
		$filters.tags.length ||
		$filters.sender ||
		$filters.startDate ||
		$filters.endDate ||
		$filters.hasAttachments !== null ||
		$filters.isUnread !== null
	)
);
