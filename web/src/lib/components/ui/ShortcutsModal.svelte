<script lang="ts">
	import { fade, scale } from 'svelte/transition';
	import {
		getShortcutsByCategory,
		formatKeyForDisplay,
		categoryNames,
		type ShortcutCategory
	} from '$lib/keyboard/shortcuts';
	import { keyboardStore, shortcutsModalOpen, keyboardContext } from '$lib/stores/keyboard';

	let searchQuery = '';
	let modalElement: HTMLDivElement;

	// Get all shortcuts grouped by category
	const shortcutsByCategory = getShortcutsByCategory();

	// Filter shortcuts based on search
	$: filteredShortcuts = (() => {
		const query = searchQuery.toLowerCase().trim();
		if (!query) return shortcutsByCategory;

		const result: Record<ShortcutCategory, Array<{ key: string; def: any }>> = {
			navigation: [],
			list: [],
			actions: [],
			thread: [],
			global: []
		};

		for (const [category, items] of Object.entries(shortcutsByCategory) as [
			ShortcutCategory,
			Array<{ key: string; def: any }>
		][]) {
			result[category] = items.filter(
				({ key, def }) =>
					key.toLowerCase().includes(query) ||
					def.description.toLowerCase().includes(query) ||
					def.action.toLowerCase().includes(query)
			);
		}

		return result;
	})();

	// Check if shortcut is active in current context
	function isActiveInContext(def: any): boolean {
		if (!def.context) return true;
		if (Array.isArray(def.context)) {
			return def.context.includes($keyboardContext);
		}
		return def.context === $keyboardContext;
	}

	function close() {
		keyboardStore.closeShortcutsModal();
		searchQuery = '';
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			event.preventDefault();
			close();
		}
	}

	function handleBackdropClick(event: MouseEvent) {
		if (event.target === event.currentTarget) {
			close();
		}
	}

	// Focus search on open
	$: if ($shortcutsModalOpen) {
		setTimeout(() => {
			const input = modalElement?.querySelector<HTMLInputElement>('input');
			input?.focus();
		}, 10);
		document.body.style.overflow = 'hidden';
	} else {
		document.body.style.overflow = '';
	}

	// Category order for display
	const categoryOrder: ShortcutCategory[] = ['navigation', 'list', 'thread', 'actions', 'global'];
</script>

<svelte:window on:keydown={$shortcutsModalOpen ? handleKeydown : undefined} />

{#if $shortcutsModalOpen}
	<!-- Backdrop -->
	<div
		class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 dark:bg-black/70 backdrop-blur-sm"
		transition:fade={{ duration: 150 }}
		role="dialog"
		tabindex="-1"
		aria-modal="true"
		aria-labelledby="shortcuts-title"
	>
		<button
			type="button"
			class="absolute inset-0 cursor-default"
			on:click={close}
			aria-label="Close keyboard shortcuts"
		/>

		<!-- Modal content container -->
		<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
		<div
			bind:this={modalElement}
			role="document"
			class="relative bg-white dark:bg-dark-surface-secondary rounded-xl shadow-strong dark:shadow-dark-strong w-full max-w-2xl max-h-[80vh] overflow-hidden flex flex-col"
			transition:scale={{ duration: 150, start: 0.95 }}
			on:click|stopPropagation
			on:keydown|stopPropagation
		>
			<!-- Header -->
			<div
				class="flex items-center justify-between px-6 py-4 border-b border-bg-tertiary dark:border-dark-border"
			>
				<div class="flex items-center gap-3">
					<div class="w-8 h-8 rounded-lg bg-accent-blue/10 flex items-center justify-center">
						<span class="text-lg">⌨️</span>
					</div>
					<h2
						id="shortcuts-title"
						class="text-lg font-semibold text-text-primary dark:text-dark-text-primary"
					>
						Keyboard Shortcuts
					</h2>
				</div>
				<button
					on:click={close}
					class="p-1 rounded-lg text-text-muted dark:text-dark-text-muted hover:text-text-primary dark:hover:text-dark-text-primary hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary transition-colors"
					aria-label="Close modal"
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

			<!-- Search -->
			<div class="px-6 py-3 border-b border-bg-tertiary dark:border-dark-border">
				<div class="relative">
					<svg
						class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted dark:text-dark-text-muted"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
						/>
					</svg>
					<input
						type="text"
						bind:value={searchQuery}
						placeholder="Search shortcuts..."
						class="w-full pl-10 pr-4 py-2 rounded-lg border border-bg-tertiary dark:border-dark-border
						       bg-bg-primary dark:bg-dark-surface-tertiary
						       text-text-primary dark:text-dark-text-primary placeholder-text-muted dark:placeholder-dark-text-muted text-sm
						       focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent"
					/>
				</div>
			</div>

			<!-- Content -->
			<div class="flex-1 overflow-y-auto px-6 py-4">
				<div class="grid grid-cols-2 gap-6">
					{#each categoryOrder as category}
						{@const items = filteredShortcuts[category]}
						{#if items.length > 0}
							<div class="space-y-3">
								<h3
									class="text-sm font-semibold text-text-secondary dark:text-dark-text-secondary uppercase tracking-wider"
								>
									{categoryNames[category]}
								</h3>
								<div class="space-y-2">
									{#each items as { key, def }}
										{@const active = isActiveInContext(def)}
										<div
											class="flex items-center justify-between py-1.5 px-2 rounded-md
                                       {active
												? 'bg-bg-secondary dark:bg-dark-surface-tertiary'
												: 'opacity-50'}"
										>
											<span class="text-sm text-text-primary dark:text-dark-text-primary"
												>{def.description}</span
											>
											<kbd
												class="inline-flex items-center gap-1 px-2 py-0.5 rounded
												       bg-bg-tertiary dark:bg-dark-surface
												       text-xs font-mono text-text-secondary dark:text-dark-text-secondary
												       {active ? '' : 'opacity-60'}"
											>
												{formatKeyForDisplay(key)}
											</kbd>
										</div>
									{/each}
								</div>
							</div>
						{/if}
					{/each}
				</div>

				{#if Object.values(filteredShortcuts).every((arr) => arr.length === 0)}
					<div class="text-center py-8 text-text-muted dark:text-dark-text-muted">
						<p>No shortcuts found matching "{searchQuery}"</p>
					</div>
				{/if}
			</div>

			<!-- Footer -->
			<div
				class="px-6 py-3 border-t border-bg-tertiary dark:border-dark-border bg-bg-primary dark:bg-dark-surface-tertiary text-xs text-text-muted dark:text-dark-text-muted flex items-center justify-between"
			>
				<span>
					Current context: <span
						class="font-medium text-text-secondary dark:text-dark-text-secondary capitalize"
						>{$keyboardContext}</span
					>
				</span>
				<span class="flex items-center gap-2">
					<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface font-mono">?</kbd>
					<span>to show/hide</span>
				</span>
			</div>
		</div>
	</div>
{/if}
