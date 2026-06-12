<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { navigationStore, isMobile } from '$lib/stores/navigation';
	import {
		searchStore,
		searchQuery,
		searchResults,
		searchTotalCount,
		searchExecutionTime,
		searchIsLoading,
		searchIsLoadingMore,
		searchFilters,
		searchSortBy,
		searchHasMore,
		recentSearches,
		hasActiveFilters,
		type SortOption
	} from '$lib/stores/search';
	import {
		SearchInput,
		SearchResults,
		SearchFilters,
		ActiveFilters,
		SearchSuggestions,
		SearchStats
	} from '$lib/components/search';
	import type { StorageBucket, OverlayTag } from '$lib/types/api';
	import type { PageData } from './$types';

	export let data: PageData;

	let inputValue = '';
	let showSuggestions = false;
	let showFilters = true;
	let showMobileFilters = false;

	// Initialize from URL params on mount
	onMount(() => {
		navigationStore.setPageTitle('Search');

		// Set initial query from URL
		if (data.initialQuery) {
			inputValue = data.initialQuery;
			searchStore.setQuery(data.initialQuery);

			// Apply initial filters from URL
			if (data.initialFilters.bucket) {
				searchStore.toggleBucketFilter(data.initialFilters.bucket as StorageBucket);
			}
			if (data.initialFilters.tag) {
				searchStore.toggleTagFilter(data.initialFilters.tag as OverlayTag);
			}
			if (data.initialFilters.from) {
				searchStore.setFilter('sender', data.initialFilters.from);
			}
			if (data.initialFilters.startDate) {
				searchStore.setFilter('startDate', data.initialFilters.startDate);
			}
			if (data.initialFilters.endDate) {
				searchStore.setFilter('endDate', data.initialFilters.endDate);
			}
			if (data.initialFilters.hasAttachments) {
				searchStore.setFilter('hasAttachments', true);
			}
			if (data.initialFilters.unread) {
				searchStore.setFilter('isUnread', true);
			}

			// Perform search
			searchStore.search(data.initialQuery);
		}
	});

	onDestroy(() => {
		// Don't reset store - keep results for back navigation
	});

	function handleSearch(event: CustomEvent<{ query: string }>) {
		const query = event.detail.query;
		inputValue = query;
		showSuggestions = false;

		// Update URL with query
		updateUrl(query);

		// Perform search
		searchStore.search(query);
	}

	function handleInput(event: CustomEvent<{ query: string }>) {
		inputValue = event.detail.query;
		showSuggestions = inputValue.length === 0;
	}

	function handleFocus() {
		if (inputValue.length === 0) {
			showSuggestions = true;
		}
	}

	function handleBlur() {
		// Delay to allow click on suggestions
		setTimeout(() => {
			showSuggestions = false;
		}, 200);
	}

	function handleClear() {
		inputValue = '';
		searchStore.clearResults();
		updateUrl('');
	}

	function handleEscape() {
		showSuggestions = false;
	}

	function handleSuggestionSelect(event: CustomEvent<{ query: string }>) {
		const query = event.detail.query;
		inputValue = query;
		showSuggestions = false;
		updateUrl(query);
		searchStore.search(query);
	}

	function handleRemoveRecentSearch(event: CustomEvent<{ query: string }>) {
		searchStore.removeRecentSearch(event.detail.query);
	}

	function handleClearAllRecent() {
		searchStore.clearRecentSearches();
	}

	function handleSortChange(event: CustomEvent<{ sortBy: SortOption }>) {
		searchStore.setSortBy(event.detail.sortBy);
	}

	function handleLoadMore() {
		searchStore.loadMore();
	}

	function handleFilterChange(event: CustomEvent<{ filters: typeof $searchFilters }>) {
		// Update filters and re-search
		const { filters } = event.detail;
		if (filters.startDate !== $searchFilters.startDate) {
			searchStore.setFilter('startDate', filters.startDate);
		}
		if (filters.endDate !== $searchFilters.endDate) {
			searchStore.setFilter('endDate', filters.endDate);
		}
		if (filters.sender !== $searchFilters.sender) {
			searchStore.setFilter('sender', filters.sender);
		}
		if (filters.hasAttachments !== $searchFilters.hasAttachments) {
			searchStore.setFilter('hasAttachments', filters.hasAttachments);
		}
		if (filters.isUnread !== $searchFilters.isUnread) {
			searchStore.setFilter('isUnread', filters.isUnread);
		}
	}

	function handleBucketToggle(event: CustomEvent<{ bucket: StorageBucket }>) {
		searchStore.toggleBucketFilter(event.detail.bucket);
	}

	function handleTagToggle(event: CustomEvent<{ tag: OverlayTag }>) {
		searchStore.toggleTagFilter(event.detail.tag);
	}

	function handleApplyFilters() {
		searchStore.applyFilters();
	}

	function handleRemoveFilter(event: CustomEvent<{ filterType: string; value?: string }>) {
		const { filterType, value } = event.detail;
		searchStore.removeFilter(filterType as keyof typeof $searchFilters, value);
		searchStore.applyFilters();
	}

	function handleClearAllFilters() {
		searchStore.clearFilters();
		searchStore.applyFilters();
	}

	function toggleFilters() {
		if ($isMobile) {
			showMobileFilters = !showMobileFilters;
		} else {
			showFilters = !showFilters;
		}
	}

	function closeMobileFilters() {
		showMobileFilters = false;
	}

	function updateUrl(query: string) {
		const url = new URL($page.url);
		if (query) {
			url.searchParams.set('q', query);
		} else {
			url.searchParams.delete('q');
		}
		goto(url.toString(), { replaceState: true, keepFocus: true });
	}

	$: hasResults = $searchResults.length > 0 || $searchIsLoading;
</script>

<div class="flex flex-col h-full bg-bg-primary dark:bg-dark-surface">
	<!-- Search Header -->
	<div
		class="bg-white dark:bg-dark-surface-secondary border-b border-bg-tertiary dark:border-dark-border"
	>
		<div class="max-w-4xl mx-auto px-3 md:px-4 py-4 md:py-6">
			<!-- Search Input -->
			<div class="relative">
				<SearchInput
					bind:value={inputValue}
					placeholder="Search emails..."
					autofocus={true}
					loading={$searchIsLoading}
					size="lg"
					on:search={handleSearch}
					on:input={handleInput}
					on:focus={handleFocus}
					on:blur={handleBlur}
					on:clear={handleClear}
					on:escape={handleEscape}
				/>

				<!-- Suggestions Dropdown -->
				{#if showSuggestions && !hasResults}
					<div class="absolute top-full left-0 right-0 mt-2 z-20">
						<SearchSuggestions
							recentSearches={$recentSearches}
							show={true}
							on:select={handleSuggestionSelect}
							on:remove={handleRemoveRecentSearch}
							on:clearAll={handleClearAllRecent}
						/>
					</div>
				{/if}
			</div>

			<!-- Filter toggle button -->
			<div class="flex items-center justify-between mt-4">
				<button
					class="flex items-center gap-2 text-sm text-text-muted hover:text-text-primary transition-colors"
					on:click={toggleFilters}
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z"
						/>
					</svg>
					{showFilters ? 'Hide' : 'Show'} Filters
				</button>

				{#if $searchQuery || $hasActiveFilters}
					<span class="text-sm text-text-muted">
						Press <kbd class="px-1.5 py-0.5 bg-bg-secondary rounded text-xs font-mono">Enter</kbd> to
						search
					</span>
				{/if}
			</div>
		</div>
	</div>

	<!-- Active Filters Bar -->
	<ActiveFilters
		filters={$searchFilters}
		on:remove={handleRemoveFilter}
		on:clearAll={handleClearAllFilters}
	/>

	<!-- Main Content -->
	<div class="flex-1 flex overflow-hidden">
		<!-- Filter Sidebar (desktop) -->
		{#if !$isMobile}
			<SearchFilters
				filters={$searchFilters}
				collapsed={!showFilters}
				on:change={handleFilterChange}
				on:toggleBucket={handleBucketToggle}
				on:toggleTag={handleTagToggle}
				on:apply={handleApplyFilters}
			/>
		{/if}

		<!-- Results Area -->
		<div class="flex-1 flex flex-col overflow-hidden">
			{#if hasResults || $searchTotalCount > 0}
				<!-- Stats Bar -->
				<SearchStats
					totalCount={$searchTotalCount}
					executionTimeMs={$searchExecutionTime}
					sortBy={$searchSortBy}
					on:sort={handleSortChange}
				/>
			{/if}

			<!-- Results List -->
			{#if $searchIsLoading && $searchResults.length === 0}
				<!-- Loading State -->
				<div class="flex-1 flex items-center justify-center">
					<div class="flex flex-col items-center gap-4">
						<svg class="w-10 h-10 text-accent-blue animate-spin" fill="none" viewBox="0 0 24 24">
							<circle
								class="opacity-25"
								cx="12"
								cy="12"
								r="10"
								stroke="currentColor"
								stroke-width="4"
							/>
							<path
								class="opacity-75"
								fill="currentColor"
								d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
							/>
						</svg>
						<p class="text-text-muted">Searching...</p>
					</div>
				</div>
			{:else}
				<SearchResults
					results={$searchResults}
					query={$searchQuery}
					hasFilters={$hasActiveFilters}
					hasMore={$searchHasMore}
					isLoadingMore={$searchIsLoadingMore}
					on:loadMore={handleLoadMore}
				/>
			{/if}
		</div>
	</div>
</div>

<!-- Mobile Filter Bottom Sheet -->
{#if $isMobile && showMobileFilters}
	<div
		class="fixed inset-0 z-50 bg-black/50"
		role="button"
		tabindex="0"
		on:click={closeMobileFilters}
		on:keydown={(e) => e.key === 'Enter' && closeMobileFilters()}
		aria-label="Close filters"
	>
		<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
		<div
			class="absolute bottom-0 left-0 right-0 bg-white dark:bg-dark-surface-secondary rounded-t-2xl max-h-[80vh] overflow-auto"
			role="dialog"
			aria-modal="true"
			aria-label="Search filters"
			on:click|stopPropagation
			on:keydown|stopPropagation
			style="padding-bottom: env(safe-area-inset-bottom, 0px);"
		>
			<!-- Handle bar -->
			<div class="flex justify-center pt-3 pb-2">
				<div class="w-10 h-1 bg-bg-tertiary dark:bg-dark-border rounded-full"></div>
			</div>

			<!-- Header -->
			<div
				class="flex items-center justify-between px-4 pb-3 border-b border-bg-tertiary dark:border-dark-border"
			>
				<h3 class="text-lg font-semibold text-text-primary dark:text-dark-text-primary">Filters</h3>
				<button
					class="p-2 -mr-2 text-text-muted dark:text-dark-text-muted"
					on:click={closeMobileFilters}
					aria-label="Close filters"
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M6 18L18 6M6 6l12 12"
						/>
					</svg>
				</button>
			</div>

			<!-- Filter content -->
			<div class="p-4">
				<SearchFilters
					filters={$searchFilters}
					collapsed={false}
					isMobile={true}
					on:change={handleFilterChange}
					on:toggleBucket={handleBucketToggle}
					on:toggleTag={handleTagToggle}
					on:apply={() => {
						handleApplyFilters();
						closeMobileFilters();
					}}
				/>
			</div>
		</div>
	</div>
{/if}
