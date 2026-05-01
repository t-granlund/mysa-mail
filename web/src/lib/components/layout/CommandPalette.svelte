<script lang="ts">
	import { onMount, onDestroy, tick } from 'svelte';
	import { goto } from '$app/navigation';
	import { fade, scale, fly } from 'svelte/transition';
	import { cubicOut } from 'svelte/easing';
	import { navigationStore, commandPaletteOpen, isMobile } from '$lib/stores/navigation';
	import {
		commandsStore,
		groupedCommands,
		visibleCommandsList,
		commandSearchQuery,
		isEmailSearchMode,
		categoryLabels,
		recentCommands,
		type Command,
		type CommandCategory
	} from '$lib/stores/commands';
	import { searchStore, searchResults } from '$lib/stores/search';
	import CommandGroup from '$lib/components/command/CommandGroup.svelte';
	import RecentCommands from '$lib/components/command/RecentCommands.svelte';
	import { Icon } from '$lib/components/ui';

	let searchQuery = '';
	let focusedIndex = 0;
	let emailFocusedIndex = 0; // Separate index for email results navigation
	let inputElement: HTMLInputElement;
	let resultsContainer: HTMLDivElement;
	let isSearching = false;

	// Sync search query to store
	$: commandsStore.setSearchQuery(searchQuery);

	// Reset focused index when results change
	$: if ($visibleCommandsList) {
		focusedIndex = Math.min(focusedIndex, Math.max(0, $visibleCommandsList.length - 1));
	}

	// Reset email focused index when search results change
	$: if ($searchResults) {
		emailFocusedIndex = Math.min(
			emailFocusedIndex,
			Math.max(0, Math.min($searchResults.length, 5) - 1)
		);
	}

	// Auto-focus input when palette opens
	$: if ($commandPaletteOpen && inputElement) {
		tick().then(() => inputElement?.focus());
	}

	// Email search mode - debounced search
	let emailSearchTimeout: ReturnType<typeof setTimeout>;
	$: if ($isEmailSearchMode && searchQuery.length > 1) {
		const query = searchQuery.slice(1).trim(); // Remove '>' prefix
		if (query.length >= 2) {
			clearTimeout(emailSearchTimeout);
			emailSearchTimeout = setTimeout(() => {
				isSearching = true;
				searchStore.search(query).finally(() => {
					isSearching = false;
				});
			}, 300);
		}
	}

	function close() {
		navigationStore.closeCommandPalette();
		searchQuery = '';
		focusedIndex = 0;
		commandsStore.clearSearchQuery();
	}

	function executeCommand(command: Command) {
		command.action();
		commandsStore.recordCommandUsage(command.id);
		close();
	}

	function handleSelect(globalIndex: number) {
		focusedIndex = globalIndex;
	}

	function handleExecute(event: CustomEvent<Command>) {
		executeCommand(event.detail);
	}

	function goToSearchPage() {
		const query = searchQuery.slice(1).trim();
		if (query) {
			goto(`/search?q=${encodeURIComponent(query)}`);
		} else {
			goto('/search');
		}
		close();
	}

	function goToEmailResult(messageId: string) {
		goto(`/messages/${messageId}`);
		close();
	}

	function handleKeydown(event: KeyboardEvent) {
		if (!$commandPaletteOpen) return;

		switch (event.key) {
			case 'ArrowDown':
				event.preventDefault();
				if ($isEmailSearchMode) {
					// Navigate email results (max 5 shown)
					const maxEmailIndex = Math.min($searchResults.length, 5) - 1;
					emailFocusedIndex = Math.min(emailFocusedIndex + 1, maxEmailIndex);
					scrollToFocusedEmail();
				} else {
					focusedIndex = Math.min(focusedIndex + 1, $visibleCommandsList.length - 1);
					scrollToFocused();
				}
				break;
			case 'ArrowUp':
				event.preventDefault();
				if ($isEmailSearchMode) {
					// Navigate email results
					emailFocusedIndex = Math.max(emailFocusedIndex - 1, 0);
					scrollToFocusedEmail();
				} else {
					focusedIndex = Math.max(focusedIndex - 1, 0);
					scrollToFocused();
				}
				break;
			case 'Enter':
				event.preventDefault();
				if ($isEmailSearchMode) {
					// If there are results and one is focused, go to that email
					const visibleResults = $searchResults.slice(0, 5);
					if (visibleResults[emailFocusedIndex]) {
						goToEmailResult(visibleResults[emailFocusedIndex].id);
					} else {
						goToSearchPage();
					}
				} else if ($visibleCommandsList[focusedIndex]) {
					executeCommand($visibleCommandsList[focusedIndex]);
				}
				break;
			case 'Escape':
				event.preventDefault();
				close();
				break;
			case 'Tab':
				// Prevent tab from leaving the modal
				event.preventDefault();
				if (event.shiftKey) {
					focusedIndex = Math.max(focusedIndex - 1, 0);
				} else {
					focusedIndex = Math.min(focusedIndex + 1, $visibleCommandsList.length - 1);
				}
				scrollToFocused();
				break;
		}
	}

	function scrollToFocused() {
		tick().then(() => {
			const focused = resultsContainer?.querySelector('[data-focused="true"]');
			focused?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
		});
	}

	function scrollToFocusedEmail() {
		tick().then(() => {
			const focused = resultsContainer?.querySelector('[data-email-focused="true"]');
			focused?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
		});
	}

	function handleBackdropClick(event: MouseEvent) {
		if (event.target === event.currentTarget) {
			close();
		}
	}

	// Calculate group start indices for keyboard navigation
	function getGroupStartIndex(groupIndex: number): number {
		const groups = [
			$recentCommands.length,
			$groupedCommands.navigation.length,
			$groupedCommands.actions.length,
			$groupedCommands['quick-actions'].length
		];
		return groups.slice(0, groupIndex).reduce((sum, len) => sum + len, 0);
	}

	// Check if we should show the recent section
	$: showRecent = !searchQuery.trim() && $recentCommands.length > 0;

	// Category order for rendering
	const categoryOrder: CommandCategory[] = ['navigation', 'actions', 'quick-actions', 'search'];

	// Cleanup timeout on destroy to prevent memory leaks
	onDestroy(() => {
		if (emailSearchTimeout) {
			clearTimeout(emailSearchTimeout);
		}
	});
</script>

<svelte:window on:keydown={handleKeydown} />

{#if $commandPaletteOpen}
	<!-- Backdrop -->
	<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
	<div
		class="command-backdrop"
		transition:fade={{ duration: 150 }}
		on:click={handleBackdropClick}
		on:keydown
		role="dialog"
		aria-modal="true"
		aria-label="Command palette"
	>
		<!-- Modal -->
		<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
		<div
			class="command-modal"
			role="listbox"
			tabindex="-1"
			transition:scale={{ duration: 200, start: 0.95, easing: cubicOut }}
			on:click|stopPropagation
			on:keydown|stopPropagation
		>
			<!-- Search Input -->
			<div class="command-search">
				<div class="search-icon-wrapper">
					{#if $isEmailSearchMode}
						<span class="search-mode-icon"><Icon name="Mail" size={20} strokeWidth={1.5} /></span>
					{:else}
						<svg class="search-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
							/>
						</svg>
					{/if}
				</div>
				<input
					bind:this={inputElement}
					bind:value={searchQuery}
					type="text"
					class="search-input"
					placeholder={$isEmailSearchMode ? 'Search emails...' : 'Type a command or search...'}
					autocomplete="off"
					spellcheck="false"
				/>
				<div class="search-hints">
					{#if !$isEmailSearchMode}
						<span class="hint-text" in:fly={{ x: 10, duration: 150 }}>
							<kbd class="hint-key">&gt;</kbd> for email search
						</span>
					{/if}
					<kbd class="hint-key escape-hint">esc</kbd>
				</div>
			</div>

			<!-- Results -->
			<div class="command-results" bind:this={resultsContainer}>
				{#if $isEmailSearchMode}
					<!-- Email Search Mode -->
					<div class="email-search-results" in:fly={{ y: 8, duration: 150 }}>
						{#if isSearching}
							<div class="search-loading">
								<div class="loading-spinner"></div>
								<span>Searching emails...</span>
							</div>
						{:else if $searchResults.length > 0}
							<div class="email-results-header">
								<span class="results-count">{$searchResults.length} results</span>
								<button class="view-all-btn" on:click={goToSearchPage}>
									View all <span class="arrow">→</span>
								</button>
							</div>
							{#each $searchResults.slice(0, 5) as result, i (result.id)}
								<button
									class="email-result-item {emailFocusedIndex === i ? 'email-result-focused' : ''}"
									data-email-focused={emailFocusedIndex === i}
									on:click={() => goToEmailResult(result.id)}
									on:mouseenter={() => (emailFocusedIndex = i)}
								>
									<div class="email-from">
										{result.from?.emailAddress?.name ||
											result.from?.emailAddress?.address ||
											'Unknown'}
									</div>
									<div class="email-subject">{result.subject || '(No subject)'}</div>
									<div class="email-preview">{result.bodyPreview?.slice(0, 60) || ''}...</div>
								</button>
							{/each}
						{:else if searchQuery.length > 2}
							<div class="no-results">
								<span class="no-results-icon"
									><Icon name="SearchX" size={32} strokeWidth={1.5} /></span
								>
								<span>No emails found</span>
								<button class="advanced-search-btn" on:click={goToSearchPage}>
									Try advanced search
								</button>
							</div>
						{:else}
							<div class="search-hint-message">
								<span class="hint-icon"><Icon name="Lightbulb" size={20} strokeWidth={1.5} /></span>
								<span>Type at least 2 characters to search emails</span>
							</div>
						{/if}
					</div>
				{:else}
					<!-- Command Mode -->
					{#if $visibleCommandsList.length === 0}
						<div class="no-results" in:fly={{ y: 8, duration: 150 }}>
							<span class="no-results-icon"
								><Icon name="HelpCircle" size={32} strokeWidth={1.5} /></span
							>
							<span>No commands found</span>
							<span class="no-results-hint">Try a different search term</span>
						</div>
					{:else}
						<!-- Recent Commands -->
						{#if showRecent}
							<RecentCommands
								selectedIndex={focusedIndex}
								startIndex={0}
								on:execute={handleExecute}
								on:select={(e) => handleSelect(e.detail)}
							/>
						{/if}

						<!-- Command Groups -->
						{#each categoryOrder as category, groupIdx}
							{@const commands = $groupedCommands[category]}
							{@const startIndex = getGroupStartIndex(showRecent ? groupIdx + 1 : groupIdx)}
							{#if commands.length > 0}
								<CommandGroup
									title={categoryLabels[category]}
									{commands}
									selectedIndex={focusedIndex}
									{startIndex}
									staggerDelay={groupIdx * 30}
									on:execute={handleExecute}
									on:select={(e) => handleSelect(e.detail)}
								/>
							{/if}
						{/each}
					{/if}
				{/if}
			</div>

			<!-- Footer -->
			<div class="command-footer">
				<div class="footer-hints">
					<span class="footer-hint">
						<kbd>↑↓</kbd> navigate
					</span>
					<span class="footer-hint">
						<kbd>↵</kbd> select
					</span>
					<span class="footer-hint">
						<kbd>esc</kbd> close
					</span>
				</div>
				<div class="footer-branding">
					<span class="brand-icon"><Icon name="Brain" size={14} strokeWidth={1.5} /></span>
					<span class="brand-name">Mysa Mail</span>
				</div>
			</div>
		</div>
	</div>
{/if}

<style>
	/* Backdrop */
	.command-backdrop {
		position: fixed;
		inset: 0;
		z-index: 100;
		display: flex;
		align-items: flex-start;
		justify-content: center;
		padding-top: 12vh;
		background: rgba(0, 0, 0, 0.5);
		backdrop-filter: blur(4px);
	}

	/* Mobile: full screen */
	@media (max-width: 767px) {
		.command-backdrop {
			padding: 0;
			align-items: stretch;
		}
	}

	/* Modal */
	.command-modal {
		width: 100%;
		max-width: 560px;
		max-height: 70vh;
		background: var(--color-bg-primary, #ffffff);
		border-radius: 0.75rem;
		box-shadow:
			0 25px 50px -12px rgba(0, 0, 0, 0.25),
			0 0 0 1px rgba(0, 0, 0, 0.05);
		overflow: hidden;
		display: flex;
		flex-direction: column;
	}

	/* Mobile: full screen modal */
	@media (max-width: 767px) {
		.command-modal {
			max-width: 100%;
			max-height: 100%;
			height: 100%;
			border-radius: 0;
		}
	}

	/* Search Input */
	.command-search {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		padding: 0.875rem 1rem;
		border-bottom: 1px solid var(--color-border, #e5e7eb);
		background: var(--color-bg-secondary, #f9fafb);
	}

	.search-icon-wrapper {
		flex-shrink: 0;
	}

	.search-icon {
		width: 1.25rem;
		height: 1.25rem;
		color: var(--color-text-muted, #6b7280);
	}

	.search-mode-icon {
		font-size: 1.125rem;
	}

	.search-input {
		flex: 1;
		background: transparent;
		border: none;
		outline: none;
		font-size: 1rem;
		color: var(--color-text-primary, #111827);
	}

	.search-input::placeholder {
		color: var(--color-text-muted, #9ca3af);
	}

	.search-hints {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		flex-shrink: 0;
	}

	.hint-text {
		font-size: 0.75rem;
		color: var(--color-text-muted, #6b7280);
		display: flex;
		align-items: center;
		gap: 0.25rem;
	}

	.hint-key {
		padding: 0.125rem 0.375rem;
		font-size: 0.6875rem;
		font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, monospace;
		font-weight: 500;
		background: var(--color-bg-tertiary, #e5e7eb);
		border-radius: 0.25rem;
		color: var(--color-text-muted, #6b7280);
	}

	.escape-hint {
		margin-left: 0.25rem;
	}

	/* Results */
	.command-results {
		flex: 1;
		overflow-y: auto;
		min-height: 200px;
		max-height: calc(70vh - 120px);
	}

	/* Mobile: full height results */
	@media (max-width: 767px) {
		.command-results {
			max-height: none;
			min-height: 0;
		}
	}

	/* Email Search Results */
	.email-search-results {
		padding: 8px 0; /* space-2 */
	}

	/* Staggered animation for email results */
	@keyframes emailResultFadeIn {
		from {
			opacity: 0;
			transform: translateY(4px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	.email-results-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 8px 16px; /* space-2 vertical, space-4 horizontal */
		margin-bottom: 4px;
	}

	.results-count {
		font-size: 12px; /* caption */
		font-weight: 500;
		color: var(--color-text-muted, #6b7280);
		letter-spacing: 0.01em;
	}

	.view-all-btn {
		font-size: 12px; /* caption */
		font-weight: 500;
		color: var(--color-accent-blue, #3b82f6);
		background: none;
		border: none;
		border-radius: 4px;
		padding: 4px 8px;
		margin: -4px -8px; /* Expand clickable area */
		cursor: pointer;
		display: flex;
		align-items: center;
		gap: 4px;
		transition:
			background-color 150ms ease,
			color 150ms ease;
	}

	.view-all-btn:hover {
		background: var(--color-accent-blue-10, rgba(59, 130, 246, 0.1));
	}

	.view-all-btn:active {
		background: var(--color-accent-blue-20, rgba(59, 130, 246, 0.15));
	}

	.view-all-btn .arrow {
		transition: transform 150ms ease;
	}

	.view-all-btn:hover .arrow {
		transform: translateX(2px);
	}

	.email-result-item {
		width: calc(100% - 16px); /* space-2 on each side */
		margin: 0 8px;
		padding: 12px; /* space-3 - design system recommended */
		min-height: 44px; /* touch target */
		text-align: left;
		background: transparent;
		border: 2px solid transparent; /* Reserve space for focus ring */
		border-radius: 6px; /* radius-md from design system */
		cursor: pointer;
		transition:
			background-color 150ms ease,
			border-color 150ms ease,
			box-shadow 150ms ease,
			transform 150ms ease; /* duration-normal */
		-webkit-tap-highlight-color: transparent;
		animation: emailResultFadeIn 150ms ease backwards;
	}

	/* Stagger animation for each result (accounting for header being first child) */
	.email-result-item:nth-of-type(1) {
		animation-delay: 0ms;
	}
	.email-result-item:nth-of-type(2) {
		animation-delay: 30ms;
	}
	.email-result-item:nth-of-type(3) {
		animation-delay: 60ms;
	}
	.email-result-item:nth-of-type(4) {
		animation-delay: 90ms;
	}
	.email-result-item:nth-of-type(5) {
		animation-delay: 120ms;
	}

	.email-result-item:hover {
		background: var(--color-bg-secondary, #f9fafb);
		transform: translateX(2px); /* Subtle shift on hover */
	}

	.email-result-item.email-result-focused {
		background: var(--color-bg-secondary, #f3f4f6);
		border-color: var(--color-accent-blue, #3b82f6);
		box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.15); /* Subtle outer glow for focus */
	}

	/* Combined hover + focus state */
	.email-result-item.email-result-focused:hover {
		background: var(--color-bg-tertiary, #f3f4f6);
	}

	.email-from {
		font-size: 14px; /* body-sm from design system */
		font-weight: 600; /* semibold */
		color: var(--color-text-primary, #111827);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
		letter-spacing: -0.01em; /* Slightly tighter for headers */
	}

	.email-subject {
		font-size: 13px; /* caption size from design system */
		font-weight: 400;
		color: var(--color-text-secondary, #4b5563); /* text-secondary for descriptions */
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
		margin-top: 2px; /* half of space-1 */
		line-height: 1.4;
	}

	.email-preview {
		font-size: 12px; /* text-xs from design system */
		font-weight: 400;
		color: var(--color-text-muted, #6b7280); /* text-muted for metadata */
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
		margin-top: 4px; /* space-1 */
		line-height: 1.5;
	}

	/* Loading */
	.search-loading {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 12px; /* space-3 */
		padding: 32px; /* space-8 */
		color: var(--color-text-muted, #6b7280);
		font-size: 14px;
		animation: fadeIn 150ms ease;
	}

	@keyframes fadeIn {
		from {
			opacity: 0;
		}
		to {
			opacity: 1;
		}
	}

	.loading-spinner {
		width: 18px;
		height: 18px;
		border: 2px solid var(--color-border, #e5e7eb);
		border-top-color: var(--color-accent-blue, #3b82f6);
		border-radius: 50%;
		animation: spin 0.75s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	/* Reduced motion support for accessibility */
	@media (prefers-reduced-motion: reduce) {
		.email-result-item {
			animation: none;
			transition:
				background-color 150ms ease,
				border-color 150ms ease;
		}

		.email-result-item:hover {
			transform: none;
		}

		.view-all-btn:hover .arrow {
			transform: none;
		}

		.loading-spinner {
			animation: none;
			border-color: var(--color-accent-blue, #3b82f6);
			opacity: 0.6;
		}
	}

	/* No Results */
	.no-results {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		padding: 2rem;
		color: var(--color-text-muted, #6b7280);
	}

	.no-results-icon {
		font-size: 2rem;
	}

	.no-results-hint {
		font-size: 0.75rem;
		color: var(--color-text-muted, #9ca3af);
	}

	.advanced-search-btn {
		margin-top: 0.5rem;
		padding: 0.5rem 1rem;
		font-size: 0.8125rem;
		color: var(--color-accent-blue, #3b82f6);
		background: var(--color-accent-blue-10, rgba(59, 130, 246, 0.1));
		border: none;
		border-radius: 0.375rem;
		cursor: pointer;
		transition: background 0.15s ease;
	}

	.advanced-search-btn:hover {
		background: var(--color-accent-blue-20, rgba(59, 130, 246, 0.2));
	}

	.search-hint-message {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		padding: 2rem;
		color: var(--color-text-muted, #6b7280);
		font-size: 0.875rem;
	}

	.hint-icon {
		font-size: 1.25rem;
	}

	/* Footer */
	.command-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0.625rem 1rem;
		padding-bottom: calc(0.625rem + env(safe-area-inset-bottom, 0px));
		background: var(--color-bg-secondary, #f9fafb);
		border-top: 1px solid var(--color-border, #e5e7eb);
	}

	/* Mobile: hide keyboard hints */
	@media (max-width: 767px) {
		.footer-hints {
			display: none;
		}
	}

	.footer-hints {
		display: flex;
		align-items: center;
		gap: 1rem;
	}

	.footer-hint {
		font-size: 0.6875rem;
		color: var(--color-text-muted, #6b7280);
		display: flex;
		align-items: center;
		gap: 0.375rem;
	}

	.footer-hint kbd {
		padding: 0.125rem 0.375rem;
		font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, monospace;
		font-weight: 500;
		background: var(--color-bg-tertiary, #e5e7eb);
		border-radius: 0.25rem;
	}

	.footer-branding {
		display: flex;
		align-items: center;
		gap: 0.375rem;
	}

	.brand-icon {
		font-size: 0.875rem;
	}

	.brand-name {
		font-size: 0.6875rem;
		font-weight: 600;
		color: var(--color-text-muted, #6b7280);
	}

	/* Dark mode */
	:global(.dark) .command-backdrop {
		background: rgba(0, 0, 0, 0.7);
	}

	:global(.dark) .command-modal {
		background: #1f2937;
		box-shadow:
			0 25px 50px -12px rgba(0, 0, 0, 0.5),
			0 0 0 1px rgba(255, 255, 255, 0.1);
	}

	:global(.dark) .command-search {
		background: #111827;
		border-color: #374151;
	}

	:global(.dark) .search-input {
		color: #f3f4f6;
	}

	:global(.dark) .search-input::placeholder {
		color: #6b7280;
	}

	:global(.dark) .hint-key {
		background: #374151;
		color: #9ca3af;
	}

	:global(.dark) .email-result-item:hover {
		background: rgba(55, 65, 81, 0.7); /* Subtle dark hover */
	}

	:global(.dark) .email-result-item.email-result-focused {
		background: rgba(55, 65, 81, 0.9);
		border-color: var(--color-accent-blue, #60a5fa); /* Lighter blue for dark mode */
		box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.2); /* Visible glow in dark mode */
	}

	:global(.dark) .email-from {
		color: #f9fafb; /* Higher contrast in dark mode */
	}

	:global(.dark) .email-subject {
		color: #d1d5db; /* text-secondary equivalent in dark */
	}

	:global(.dark) .email-preview {
		color: #9ca3af; /* text-muted equivalent in dark */
	}

	:global(.dark) .command-footer {
		background: #111827;
		border-color: #374151;
	}

	:global(.dark) .footer-hint kbd {
		background: #374151;
	}
</style>
