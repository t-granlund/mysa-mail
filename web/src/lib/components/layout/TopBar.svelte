<script lang="ts">
	import { goto } from '$app/navigation';
	import { pageTitle, isMobile, sidebarOpen } from '$lib/stores/navigation';
	import { isAuthenticated } from '$lib/stores/auth';
	import { AccountSwitcher, AddAccountModal } from '$lib/components/accounts';
	import { 
		getMicrosoftOAuthUrl, 
		getGoogleOAuthUrl, 
		addAppleAccount 
	} from '$lib/api/endpoints/accounts';

	let showAddAccountModal = false;

	// Handle account switch
	function handleAccountSwitch(event: CustomEvent<{ accountId: string }>) {
		// TODO: Reload data for the new account
		console.log('Switched to account:', event.detail.accountId);
	}

	// Handle add account modal
	function handleAddAccount() {
		showAddAccountModal = true;
	}

	// Handle OAuth provider selection
	async function handleProviderSelect(event: CustomEvent<{ provider: 'microsoft' | 'google' | 'apple' }>) {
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
			console.error('Failed to start OAuth flow:', e);
		}
	}

	// Handle iCloud submission
	async function handleiCloudSubmit(event: CustomEvent<{ email: string; password: string }>) {
		const { email, password } = event.detail;
		try {
			const result = await addAppleAccount({ email, appPassword: password });
			if (result.success) {
				console.log('iCloud account added successfully');
				// Refresh accounts list
				// TODO: Call loadAccounts() from store
			} else {
				console.error(result.message || 'Failed to add iCloud account');
			}
		} catch (e) {
			console.error('Failed to add iCloud account:', e);
		}
	}

	function handleMenuClick() {
		sidebarOpen.update(v => !v);
	}

	function handleSearchClick() {
		goto('/search');
	}
</script>

<header class="topbar">
	<!-- Left: Menu button (mobile) + Page Title -->
	<div class="topbar-left">
		{#if $isMobile}
			<button
				class="menu-btn"
				on:click={handleMenuClick}
				aria-label="Open menu"
				aria-expanded={$sidebarOpen}
			>
				<svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
				</svg>
			</button>
		{/if}
		<h1 class="page-title" class:truncate={$isMobile}>{$pageTitle}</h1>
	</div>

	<!-- Center: Could add search here -->
	<div class="topbar-center"></div>

	<!-- Right: Account Switcher + Actions -->
	<div class="topbar-right">
		{#if $isMobile}
			<!-- Mobile: Search button -->
			<button
				class="icon-btn"
				on:click={handleSearchClick}
				aria-label="Search"
			>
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
		
		<!-- Account Switcher (when authenticated) -->
		{#if $isAuthenticated}
			<AccountSwitcher 
				compact={$isMobile}
				on:switch={handleAccountSwitch}
				on:addAccount={handleAddAccount}
			/>
		{/if}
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
		padding: 0 1rem;
		background: white;
		border-bottom: 1px solid #e5e7eb;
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
		border-radius: 0.5rem;
		color: #6b7280;
		background: none;
		border: none;
		cursor: pointer;
	}

	.menu-btn:active {
		background: #f3f4f6;
	}

	.page-title {
		font-size: 1.125rem;
		font-weight: 600;
		color: #111827;
		margin: 0;
	}

	.page-title.truncate {
		max-width: 200px;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.topbar-center {
		flex: 1;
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
		color: #6b7280;
		background: none;
		border: none;
		cursor: pointer;
	}

	.icon-btn:active {
		background: #f3f4f6;
	}

	/* Dark mode */
	:global(.dark) .topbar {
		background: #1f2937;
		border-color: #374151;
	}

	:global(.dark) .menu-btn,
	:global(.dark) .icon-btn {
		color: #9ca3af;
	}

	:global(.dark) .menu-btn:active,
	:global(.dark) .icon-btn:active {
		background: #374151;
	}

	:global(.dark) .page-title {
		color: #f9fafb;
	}
</style>
