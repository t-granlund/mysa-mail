<script lang="ts">
	import { goto } from '$app/navigation';
	import {
		navigationStore,
		pageTitle,
		isMobile,
		isTablet,
		sidebarOpen
	} from '$lib/stores/navigation';
	import { searchStore, recentSearches } from '$lib/stores/search';
	import { isAuthenticated } from '$lib/stores/auth';
	import { accountsStore, isMultiAccount } from '$lib/stores/accounts';
	import { UserMenu, TokenStatus } from '$lib/components/auth';
	import { ThemeToggle } from '$lib/components/ui';
	import { MysaLogo } from '$lib/components/brand';
	import { AccountSwitcher, AddAccountModal } from '$lib/components/accounts';
	import {
		addAppleAccount,
		getMicrosoftOAuthUrl,
		getGoogleOAuthUrl
	} from '$lib/api/endpoints/accounts';
	import { toast } from '$lib/stores/toasts';

	let searchValue = '';
	let showDropdown = false;
	let inputEl: HTMLInputElement;
	let showAddAccountModal = false;

	// Handle account switch
	function handleAccountSwitch(event: CustomEvent<{ accountId: string }>) {
		// Reload data for the new account
		toast.info(`Switched to account`);
		// TODO: Trigger data refresh for new account
	}

	// Handle add account modal
	function handleAddAccount() {
		showAddAccountModal = true;
	}

	// Handle OAuth provider selection
	async function handleProviderSelect(
		event: CustomEvent<{ provider: 'microsoft' | 'google' | 'apple' }>
	) {
		const { provider } = event.detail;
		try {
			if (provider === 'microsoft') {
				const { authUrl } = await getMicrosoftOAuthUrl();
				if (authUrl) window.location.href = authUrl;
			} else if (provider === 'google') {
				const { authUrl } = await getGoogleOAuthUrl();
				if (authUrl) window.location.href = authUrl;
			}
		} catch (e) {
			toast.error('Failed to start OAuth flow');
		}
	}

	// Handle iCloud submission
	async function handleiCloudSubmit(event: CustomEvent<{ email: string; password: string }>) {
		const { email, password } = event.detail;
		try {
			const result = await addAppleAccount({ email, appPassword: password });
			if (result.success) {
				toast.success('iCloud account added successfully!');
				// Refresh accounts list
				// TODO: Fetch and update accounts store
			} else {
				toast.error(result.message || 'Failed to add iCloud account');
			}
		} catch (e) {
			toast.error('Failed to add iCloud account');
		}
	}

	function handleMenuClick() {
		navigationStore.openSidebar();
	}

	function handleSearchClick() {
		if ($isMobile) {
			// On mobile, go to search page directly
			goto('/search');
		} else {
			navigationStore.openCommandPalette();
		}
	}

	function handleSearchKeydown(event: KeyboardEvent) {
		if (event.key === 'Enter') {
			event.preventDefault();
			if (searchValue.trim()) {
				navigateToSearch(searchValue);
			} else {
				navigationStore.openCommandPalette();
			}
		} else if (event.key === 'Escape') {
			showDropdown = false;
			inputEl?.blur();
		}
	}

	function handleInputFocus() {
		showDropdown = true;
	}

	function handleInputBlur() {
		// Delay to allow click on dropdown items
		setTimeout(() => {
			showDropdown = false;
		}, 150);
	}

	function navigateToSearch(query: string) {
		showDropdown = false;
		searchValue = '';
		inputEl?.blur();
		goto(`/search?q=${encodeURIComponent(query)}`);
	}

	function handleRecentSearchClick(query: string) {
		navigateToSearch(query);
	}

	function handleViewAllSearch() {
		showDropdown = false;
		goto('/search');
	}

	function handleRemoveRecentSearch(event: Event, query: string) {
		event.stopPropagation();
		searchStore.removeRecentSearch(query);
	}
</script>

<header class="topbar" class:mobile={$isMobile}>
	<!-- Left: Menu button (mobile/tablet) + Page Title -->
	<div class="topbar-left">
		{#if $isMobile || $isTablet}
			<button
				class="menu-btn"
				on:click={handleMenuClick}
				aria-label="Open menu"
				aria-expanded={$sidebarOpen}
			>
				<svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 6h16M4 12h16M4 18h16"
					/>
				</svg>
			</button>
		{:else}
			<a href="/" class="logo-link" aria-label="Mysa Mail Home">
				<MysaLogo size={32} variant="full" />
			</a>
		{/if}
		{#if $isMobile || $isTablet}
			<h1 class="page-title" class:truncate={$isMobile}>{$pageTitle}</h1>
		{/if}
	</div>

	<!-- Center: Search (hidden on mobile) -->
	{#if !$isMobile}
		<div class="topbar-center">
			<div class="search-wrapper">
				<!-- Search Icon -->
				<div class="search-icon">
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
						/>
					</svg>
				</div>

				<!-- Input -->
				<input
					bind:this={inputEl}
					bind:value={searchValue}
					type="text"
					placeholder="Search emails..."
					class="search-input"
					on:keydown={handleSearchKeydown}
					on:focus={handleInputFocus}
					on:blur={handleInputBlur}
					aria-label="Quick search"
					aria-haspopup="listbox"
				/>

				<!-- Keyboard shortcut hint -->
				<div class="search-hint">
					<kbd class="kbd"><span>⌘</span>K</kbd>
				</div>
			</div>

			<!-- Dropdown -->
			{#if showDropdown}
				<div class="search-dropdown" role="listbox">
					{#if $recentSearches.length > 0}
						<div class="dropdown-header">
							<span>Recent</span>
						</div>
						<ul class="dropdown-list">
							{#each $recentSearches.slice(0, 5) as search}
								<li>
									<button
										class="dropdown-item"
										on:mousedown|preventDefault={() => handleRecentSearchClick(search.query)}
										role="option"
										aria-selected="false"
									>
										<div class="item-content">
											<svg
												class="w-4 h-4 text-text-muted dark:text-dark-text-muted"
												fill="none"
												stroke="currentColor"
												viewBox="0 0 24 24"
											>
												<path
													stroke-linecap="round"
													stroke-linejoin="round"
													stroke-width="2"
													d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
												/>
											</svg>
											<span class="truncate">{search.query}</span>
										</div>
										<button
											class="remove-btn"
											on:mousedown|preventDefault|stopPropagation={(e) =>
												handleRemoveRecentSearch(e, search.query)}
											title="Remove from recent searches"
											aria-label="Remove {search.query} from recent searches"
											type="button"
										>
											<svg
												class="w-4 h-4"
												fill="none"
												stroke="currentColor"
												viewBox="0 0 24 24"
												aria-hidden="true"
											>
												<path
													stroke-linecap="round"
													stroke-linejoin="round"
													stroke-width="2"
													d="M6 18L18 6M6 6l12 12"
												/>
											</svg>
										</button>
									</button>
								</li>
							{/each}
						</ul>
					{/if}

					<!-- Quick actions -->
					<div class="dropdown-footer">
						<button class="advanced-link" on:mousedown|preventDefault={handleViewAllSearch}>
							Advanced Search →
						</button>
						<div class="footer-hint">
							<kbd class="kbd small">↵</kbd>
							<span>to search</span>
						</div>
					</div>
				</div>
			{/if}
		</div>
	{/if}

	<!-- Right: Actions -->
	<div class="topbar-right">
		{#if $isMobile}
			<!-- Mobile: Search button -->
			<button class="icon-btn" on:click={handleSearchClick} aria-label="Search">
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
					/>
				</svg>
			</button>
		{/if}

		<!-- Account Switcher (when authenticated and has accounts) -->
		{#if $isAuthenticated && !$isMobile}
			<AccountSwitcher on:switch={handleAccountSwitch} on:addAccount={handleAddAccount} />
		{:else if $isAuthenticated && $isMobile}
			<AccountSwitcher compact on:switch={handleAccountSwitch} on:addAccount={handleAddAccount} />
		{/if}

		<!-- Token Status Indicator (only when authenticated) -->
		{#if $isAuthenticated && !$isMobile}
			<TokenStatus />
		{:else if $isAuthenticated && $isMobile}
			<TokenStatus compact />
		{/if}

		<ThemeToggle size="sm" />
		<UserMenu />
	</div>
</header>

<!-- Add Account Modal -->
<AddAccountModal
	bind:open={showAddAccountModal}
	on:select={handleProviderSelect}
	on:iCloudSubmit={handleiCloudSubmit}
/>

<style>
	.topbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		height: 3.5rem;
		padding: 0 1.5rem;
		background: white;
		border-bottom: 1px solid #eeeeee;
	}

	.topbar.mobile {
		padding: 0 0.75rem;
	}

	.topbar-left {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		min-width: 0;
	}

	.menu-btn {
		width: 44px;
		height: 44px;
		display: flex;
		align-items: center;
		justify-content: center;
		margin-left: -0.5rem;
		border-radius: 0.5rem;
		color: #666666;
		background: none;
		border: none;
		cursor: pointer;
		-webkit-tap-highlight-color: transparent;
	}

	.menu-btn:active {
		background: #f5f5f5;
	}

	.page-title {
		font-size: 1.125rem;
		font-weight: 600;
		color: #1a1a1a;
		margin: 0;
	}

	.page-title.truncate {
		max-width: 200px;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.logo-link {
		display: flex;
		align-items: center;
		text-decoration: none;
		border-radius: 0.375rem;
		padding: 0.25rem;
		margin: -0.25rem;
		transition: opacity 0.15s;
	}

	.logo-link:hover {
		opacity: 0.8;
	}

	.logo-link:focus-visible {
		outline: 2px solid #3b82f6;
		outline-offset: 2px;
	}

	.topbar-center {
		flex: 1;
		max-width: 28rem;
		margin: 0 2rem;
		position: relative;
	}

	.search-wrapper {
		position: relative;
	}

	.search-icon {
		position: absolute;
		left: 0.75rem;
		top: 50%;
		transform: translateY(-50%);
		color: #999999;
		pointer-events: none;
	}

	.search-input {
		width: 100%;
		height: 2.5rem;
		padding: 0 4rem 0 2.5rem;
		background: #f5f5f5;
		border: none;
		border-radius: 0.5rem;
		font-size: 0.875rem;
		color: #1a1a1a;
		transition:
			background 0.15s,
			box-shadow 0.15s;
	}

	.search-input::placeholder {
		color: #999999;
	}

	.search-input:hover {
		background: #eeeeee;
	}

	.search-input:focus {
		background: white;
		box-shadow: 0 0 0 2px #3b82f6;
		outline: none;
	}

	.search-hint {
		position: absolute;
		right: 0.75rem;
		top: 50%;
		transform: translateY(-50%);
		pointer-events: none;
	}

	.kbd {
		display: inline-flex;
		align-items: center;
		gap: 2px;
		padding: 0.125rem 0.375rem;
		font-size: 0.6875rem;
		font-family: ui-monospace, SFMono-Regular, monospace;
		font-weight: 500;
		color: #666666;
		background: white;
		border: 1px solid #eeeeee;
		border-radius: 0.25rem;
	}

	.kbd.small {
		padding: 0.0625rem 0.25rem;
		font-size: 0.625rem;
	}

	.search-dropdown {
		position: absolute;
		top: calc(100% + 0.5rem);
		left: 0;
		right: 0;
		background: white;
		border: 1px solid #eeeeee;
		border-radius: 0.5rem;
		box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
		overflow: hidden;
		z-index: 50;
	}

	.dropdown-header {
		padding: 0.5rem 0.75rem;
		background: #f5f5f5;
		font-size: 0.6875rem;
		font-weight: 500;
		color: #999999;
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.dropdown-list {
		list-style: none;
		margin: 0;
		padding: 0;
	}

	.dropdown-item {
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0.5rem 0.75rem;
		background: none;
		border: none;
		cursor: pointer;
		text-align: left;
		transition: background 0.15s;
	}

	.dropdown-item:hover {
		background: #f5f5f5;
	}

	.item-content {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		min-width: 0;
		color: #1a1a1a;
		font-size: 0.875rem;
	}

	.remove-btn {
		opacity: 0;
		padding: 0.5rem;
		min-width: 44px;
		min-height: 44px;
		display: flex;
		align-items: center;
		justify-content: center;
		color: #999999;
		background: none;
		border: none;
		border-radius: 0.375rem;
		cursor: pointer;
		transition:
			opacity 0.15s,
			color 0.15s,
			background 0.15s;
		-webkit-tap-highlight-color: transparent;
	}

	.dropdown-item:hover .remove-btn {
		opacity: 1;
	}

	.remove-btn:hover {
		color: #ef4444;
		background: rgba(239, 68, 68, 0.1);
	}

	.dropdown-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0.5rem 0.75rem;
		background: #f5f5f5;
		border-top: 1px solid #eeeeee;
	}

	.advanced-link {
		font-size: 0.75rem;
		color: #3b82f6;
		background: none;
		border: none;
		cursor: pointer;
	}

	.advanced-link:hover {
		text-decoration: underline;
	}

	.footer-hint {
		display: flex;
		align-items: center;
		gap: 0.375rem;
		font-size: 0.6875rem;
		color: #999999;
	}

	.topbar-right {
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}

	.icon-btn {
		width: 44px;
		height: 44px;
		display: flex;
		align-items: center;
		justify-content: center;
		border-radius: 0.5rem;
		color: #666666;
		background: none;
		border: none;
		cursor: pointer;
		-webkit-tap-highlight-color: transparent;
	}

	.icon-btn:active {
		background: #f5f5f5;
	}

	/* Dark mode */
	:global(.dark) .topbar {
		background: #171717;
		border-color: #27272a;
	}

	:global(.dark) .menu-btn,
	:global(.dark) .icon-btn {
		color: #a1a1aa;
	}

	:global(.dark) .menu-btn:active,
	:global(.dark) .icon-btn:active {
		background: #262626;
	}

	:global(.dark) .page-title {
		color: #fafafa;
	}

	:global(.dark) .search-input {
		background: #262626;
		color: #fafafa;
	}

	:global(.dark) .search-input::placeholder {
		color: #71717a;
	}

	:global(.dark) .search-input:hover {
		background: #27272a;
	}

	:global(.dark) .search-input:focus {
		background: #171717;
	}

	:global(.dark) .search-icon {
		color: #71717a;
	}

	:global(.dark) .kbd {
		background: #171717;
		border-color: #27272a;
		color: #71717a;
	}

	:global(.dark) .search-dropdown {
		background: #171717;
		border-color: #27272a;
		box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4);
	}

	:global(.dark) .dropdown-header {
		background: #0a0a0a;
		color: #71717a;
	}

	:global(.dark) .dropdown-item:hover {
		background: #262626;
	}

	:global(.dark) .item-content {
		color: #fafafa;
	}

	:global(.dark) .dropdown-footer {
		background: #0a0a0a;
		border-color: #27272a;
	}
</style>
