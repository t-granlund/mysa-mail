<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { goto } from '$app/navigation';
	import { currentUser, authStore, themeStore, theme, resolvedTheme } from '$lib/stores';
	import { logout } from '$lib/auth';
	import type { Theme } from '$lib/stores/theme';

	export let compact = false;

	let isOpen = false;
	let isLoggingOut = false;
	let menuElement: HTMLDivElement;

	const dispatch = createEventDispatcher();

	$: user = $currentUser;
	$: initials =
		user?.displayName
			?.split(' ')
			.map((n) => n[0])
			.join('')
			.toUpperCase()
			.slice(0, 2) || '?';

	const themeOptions: { value: Theme; label: string }[] = [
		{ value: 'light', label: 'Light' },
		{ value: 'dark', label: 'Dark' },
		{ value: 'system', label: 'System' }
	];

	function toggleMenu() {
		isOpen = !isOpen;
	}

	function closeMenu() {
		isOpen = false;
	}

	function selectTheme(newTheme: Theme) {
		themeStore.setTheme(newTheme);
	}

	async function handleLogout() {
		isLoggingOut = true;
		closeMenu();

		try {
			await logout();
			authStore.clearUser();
			dispatch('logout');
			goto('/login');
		} catch (error) {
			console.error('[UserMenu] Logout error:', error);
		} finally {
			isLoggingOut = false;
		}
	}

	function handleClickOutside(event: MouseEvent) {
		if (menuElement && !menuElement.contains(event.target as Node)) {
			closeMenu();
		}
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			closeMenu();
		}
	}
</script>

<svelte:window on:click={handleClickOutside} on:keydown={handleKeydown} />

{#if user}
	<div class="relative" bind:this={menuElement}>
		<!-- Trigger Button -->
		<button
			on:click={toggleMenu}
			class="flex items-center gap-2 p-1 rounded-lg transition-colors
				   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary
				   focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue"
			aria-expanded={isOpen}
			aria-haspopup="menu"
		>
			<!-- Avatar -->
			<div
				class="flex items-center justify-center rounded-full bg-accent-blue text-white font-medium
					   {compact ? 'w-8 h-8 text-sm' : 'w-10 h-10 text-base'}"
			>
				{#if user.photo}
					<img
						src={user.photo}
						alt={user.displayName}
						class="w-full h-full rounded-full object-cover"
					/>
				{:else}
					{initials}
				{/if}
			</div>

			{#if !compact}
				<div class="text-left hidden sm:block">
					<p
						class="text-sm font-medium text-text-primary dark:text-dark-text-primary truncate max-w-[120px]"
					>
						{user.displayName}
					</p>
				</div>
				<svg
					class="w-4 h-4 text-text-muted dark:text-dark-text-muted transition-transform {isOpen
						? 'rotate-180'
						: ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 9l-7 7-7-7"
					/>
				</svg>
			{/if}
		</button>

		<!-- Dropdown Menu -->
		{#if isOpen}
			<div
				class="absolute right-0 mt-2 w-64 py-2
					   bg-white dark:bg-dark-surface-secondary
					   rounded-xl border border-bg-tertiary dark:border-dark-border
					   shadow-medium dark:shadow-dark-medium
					   z-50 animate-fade-in"
				role="menu"
			>
				<!-- User Info -->
				<div class="px-4 py-3 border-b border-bg-tertiary dark:border-dark-border">
					<p class="font-medium text-text-primary dark:text-dark-text-primary">
						{user.displayName}
					</p>
					<p class="text-sm text-text-secondary dark:text-dark-text-secondary truncate">
						{user.email}
					</p>
				</div>

				<!-- Theme Section -->
				<div class="px-4 py-3 border-b border-bg-tertiary dark:border-dark-border">
					<p
						class="text-xs font-medium text-text-muted dark:text-dark-text-muted mb-2 uppercase tracking-wide"
					>
						Theme
					</p>
					<div class="flex gap-1">
						{#each themeOptions as option (option.value)}
							<button
								on:click={() => selectTheme(option.value)}
								class="flex-1 flex items-center justify-center gap-1.5 px-2 py-1.5 text-xs font-medium rounded-lg transition-all duration-150
									   {$theme === option.value
									? 'bg-accent-blue text-white'
									: 'bg-bg-secondary dark:bg-dark-surface-tertiary text-text-secondary dark:text-dark-text-secondary hover:text-text-primary dark:hover:text-dark-text-primary'}"
							>
								{#if option.value === 'light'}
									<svg
										class="w-3.5 h-3.5"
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
								{:else if option.value === 'dark'}
									<svg
										class="w-3.5 h-3.5"
										fill="none"
										stroke="currentColor"
										viewBox="0 0 24 24"
										stroke-width="2"
									>
										<path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
									</svg>
								{:else}
									<svg
										class="w-3.5 h-3.5"
										fill="none"
										stroke="currentColor"
										viewBox="0 0 24 24"
										stroke-width="2"
									>
										<rect x="2" y="3" width="20" height="14" rx="2" />
										<path d="M8 21h8M12 17v4" />
									</svg>
								{/if}
								{option.label}
							</button>
						{/each}
					</div>
				</div>

				<!-- Menu Items -->
				<div class="py-1">
					<button
						on:click={handleLogout}
						disabled={isLoggingOut}
						class="w-full flex items-center gap-3 px-4 py-2 text-left text-sm
							   text-text-secondary dark:text-dark-text-secondary
							   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary
							   hover:text-text-primary dark:hover:text-dark-text-primary
							   disabled:opacity-50 transition-colors"
						role="menuitem"
					>
						{#if isLoggingOut}
							<svg class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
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
						{:else}
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"
								/>
							</svg>
						{/if}
						<span>{isLoggingOut ? 'Signing out...' : 'Sign out'}</span>
					</button>
				</div>
			</div>
		{/if}
	</div>
{/if}
