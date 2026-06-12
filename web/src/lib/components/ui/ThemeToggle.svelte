<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fade, scale } from 'svelte/transition';
	import { themeStore, theme, resolvedTheme, type Theme } from '$lib/stores/theme';

	export let showDropdown = true;
	export let size: 'sm' | 'md' | 'lg' = 'md';

	let isOpen = false;
	let menuElement: HTMLDivElement;

	const dispatch = createEventDispatcher<{ change: Theme }>();

	const sizeClasses = {
		sm: 'w-8 h-8',
		md: 'w-9 h-9',
		lg: 'w-10 h-10'
	};

	const iconSizes = {
		sm: 'w-4 h-4',
		md: 'w-5 h-5',
		lg: 'w-6 h-6'
	};

	const themeOptions: { value: Theme; label: string; icon: string }[] = [
		{ value: 'light', label: 'Light', icon: 'sun' },
		{ value: 'dark', label: 'Dark', icon: 'moon' },
		{ value: 'system', label: 'System', icon: 'computer' }
	];

	function handleClick() {
		if (showDropdown) {
			isOpen = !isOpen;
		} else {
			themeStore.toggleTheme();
			dispatch('change', $theme);
		}
	}

	function selectTheme(newTheme: Theme) {
		themeStore.setTheme(newTheme);
		dispatch('change', newTheme);
		isOpen = false;
	}

	function handleClickOutside(event: MouseEvent) {
		if (menuElement && !menuElement.contains(event.target as Node)) {
			isOpen = false;
		}
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			isOpen = false;
		}
	}

	$: currentIcon = $resolvedTheme === 'dark' ? 'moon' : 'sun';
	$: buttonLabel =
		$theme === 'system'
			? `Theme: System (${$resolvedTheme})`
			: `Theme: ${$theme.charAt(0).toUpperCase() + $theme.slice(1)}`;
</script>

<svelte:window on:click={handleClickOutside} on:keydown={handleKeydown} />

<div class="relative" bind:this={menuElement}>
	<!-- Toggle Button -->
	<button
		on:click={handleClick}
		class="{sizeClasses[size]} flex items-center justify-center rounded-lg
			   bg-transparent text-text-secondary dark:text-dark-text-secondary
			   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary
			   hover:text-text-primary dark:hover:text-dark-text-primary
			   transition-all duration-200
			   focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue"
		aria-label={buttonLabel}
		aria-expanded={showDropdown ? isOpen : undefined}
		aria-haspopup={showDropdown ? 'menu' : undefined}
	>
		<div class="relative {iconSizes[size]}">
			<!-- Sun Icon (light mode) -->
			{#if currentIcon === 'sun'}
				<svg
					class="absolute inset-0 transition-transform duration-300"
					in:scale={{ duration: 200, start: 0.5 }}
					out:scale={{ duration: 200, start: 0.5 }}
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					stroke-width="2"
				>
					<circle cx="12" cy="12" r="5" />
					<path
						d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"
					/>
				</svg>
			{/if}

			<!-- Moon Icon (dark mode) -->
			{#if currentIcon === 'moon'}
				<svg
					class="absolute inset-0 transition-transform duration-300"
					in:scale={{ duration: 200, start: 0.5 }}
					out:scale={{ duration: 200, start: 0.5 }}
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					stroke-width="2"
				>
					<path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
				</svg>
			{/if}
		</div>
	</button>

	<!-- Dropdown Menu -->
	{#if showDropdown && isOpen}
		<div
			class="absolute right-0 mt-2 w-40 py-1
				   bg-white dark:bg-dark-surface-secondary
				   rounded-xl border border-bg-tertiary dark:border-dark-border
				   shadow-medium dark:shadow-dark-medium
				   z-50 animate-fade-in"
			role="menu"
			transition:scale={{ duration: 150, start: 0.95 }}
		>
			{#each themeOptions as option (option.value)}
				<button
					on:click={() => selectTheme(option.value)}
					class="w-full flex items-center gap-3 px-3 py-2 text-left text-sm
						   transition-colors duration-150
						   {$theme === option.value
						? 'bg-accent-blue/10 text-accent-blue'
						: 'text-text-secondary dark:text-dark-text-secondary hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary hover:text-text-primary dark:hover:text-dark-text-primary'}"
					role="menuitem"
				>
					<!-- Theme Icon -->
					{#if option.icon === 'sun'}
						<svg
							class="w-4 h-4"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							stroke-width="2"
						>
							<circle cx="12" cy="12" r="5" />
							<path
								d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"
							/>
						</svg>
					{:else if option.icon === 'moon'}
						<svg
							class="w-4 h-4"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							stroke-width="2"
						>
							<path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
						</svg>
					{:else}
						<!-- Computer/System Icon -->
						<svg
							class="w-4 h-4"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							stroke-width="2"
						>
							<rect x="2" y="3" width="20" height="14" rx="2" />
							<path d="M8 21h8M12 17v4" />
						</svg>
					{/if}

					<span>{option.label}</span>

					<!-- Checkmark for selected -->
					{#if $theme === option.value}
						<svg
							class="w-4 h-4 ml-auto"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							stroke-width="2"
						>
							<path d="M5 13l4 4L19 7" />
						</svg>
					{/if}
				</button>
			{/each}
		</div>
	{/if}
</div>
