<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { slide, fade } from 'svelte/transition';
	import { accountsStore, activeAccount, providerInfo, type Account } from '$lib/stores/accounts';

	export let compact = false;

	const dispatch = createEventDispatcher<{
		switch: { accountId: string };
		manage: void;
		addAccount: void;
	}>();

	let isOpen = false;
	let buttonRef: HTMLButtonElement;

	$: accounts = $accountsStore.accounts;
	$: active = $activeAccount;
	$: isLoading = $accountsStore.isLoading;

	function toggleDropdown() {
		isOpen = !isOpen;
	}

	function closeDropdown() {
		isOpen = false;
	}

	function selectAccount(account: Account) {
		if (account.id !== active?.id) {
			accountsStore.setActiveAccount(account.id);
			dispatch('switch', { accountId: account.id });
		}
		closeDropdown();
	}

	function handleManage() {
		dispatch('manage');
		closeDropdown();
	}

	function handleAddAccount() {
		dispatch('addAccount');
		closeDropdown();
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			closeDropdown();
			buttonRef?.focus();
		}
	}

	function getProviderIcon(providerType: string): string {
		return providerInfo[providerType as keyof typeof providerInfo]?.icon || '';
	}

	function getProviderColor(providerType: string): string {
		return providerInfo[providerType as keyof typeof providerInfo]?.color || '#666';
	}

	function getProviderName(providerType: string): string {
		return providerInfo[providerType as keyof typeof providerInfo]?.name || 'Email';
	}
</script>

<svelte:window on:keydown={isOpen ? handleKeydown : undefined} />

<div class="relative">
	<!-- Trigger Button -->
	<button
		bind:this={buttonRef}
		on:click={toggleDropdown}
		class="flex items-center gap-2 px-3 py-2 rounded-lg transition-colors
		       hover:bg-gray-100 dark:hover:bg-gray-800
		       focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500
		       {compact ? 'min-h-[36px]' : 'min-h-[44px]'}"
		aria-expanded={isOpen}
		aria-haspopup="listbox"
		aria-label="Switch account"
		disabled={isLoading}
	>
		{#if isLoading}
			<!-- Loading spinner -->
			<svg class="animate-spin w-5 h-5 text-gray-400" fill="none" viewBox="0 0 24 24">
				<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
				<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
			</svg>
		{:else if active}
			<!-- Provider Icon -->
			<div
				class="w-6 h-6 rounded-full flex items-center justify-center"
				style="background-color: {getProviderColor(active.providerType)}20"
			>
				<svg class="w-4 h-4" viewBox="0 0 24 24" fill={getProviderColor(active.providerType)}>
					<path d={getProviderIcon(active.providerType)} />
				</svg>
			</div>

			{#if !compact}
				<div class="flex flex-col items-start text-left">
					<span class="text-sm font-medium text-gray-900 dark:text-white truncate max-w-[150px]">
						{active.displayName || active.email.split('@')[0]}
					</span>
					<span class="text-xs text-gray-500 dark:text-gray-400 truncate max-w-[150px]">
						{active.email}
					</span>
				</div>
			{/if}

			<!-- Dropdown Arrow -->
			<svg
				class="w-4 h-4 text-gray-400 transition-transform {isOpen ? 'rotate-180' : ''}"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
			</svg>
		{:else}
			<!-- No accounts -->
			<span class="text-sm text-gray-500 dark:text-gray-400">No accounts</span>
		{/if}
	</button>

	<!-- Dropdown -->
	{#if isOpen}
		<!-- Backdrop -->
		<button
			class="fixed inset-0 z-40"
			on:click={closeDropdown}
			transition:fade={{ duration: 150 }}
			aria-label="Close dropdown"
		/>

		<!-- Dropdown Menu -->
		<div
			class="absolute right-0 top-full mt-2 z-50 w-72 py-2 rounded-xl shadow-lg
			       bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700"
			transition:slide={{ duration: 150 }}
			role="listbox"
			aria-label="Select account"
		>
			<!-- Account List -->
			{#if accounts.length > 0}
				<div class="px-3 py-1">
					<span class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
						Connected Accounts
					</span>
				</div>

				{#each accounts as account (account.id)}
					<button
						on:click={() => selectAccount(account)}
						class="w-full flex items-center gap-3 px-3 py-2 text-left transition-colors
						       hover:bg-gray-50 dark:hover:bg-gray-800
						       focus:outline-none focus-visible:bg-gray-50 dark:focus-visible:bg-gray-800
						       {account.id === active?.id ? 'bg-blue-50 dark:bg-blue-900/20' : ''}"
						role="option"
						aria-selected={account.id === active?.id}
					>
						<!-- Provider Icon -->
						<div
							class="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0"
							style="background-color: {getProviderColor(account.providerType)}20"
						>
							<svg class="w-5 h-5" viewBox="0 0 24 24" fill={getProviderColor(account.providerType)}>
								<path d={getProviderIcon(account.providerType)} />
							</svg>
						</div>

						<!-- Account Info -->
						<div class="flex-1 min-w-0">
							<div class="flex items-center gap-2">
								<span class="text-sm font-medium text-gray-900 dark:text-white truncate">
									{account.displayName || account.email.split('@')[0]}
								</span>
								{#if account.isDefault}
									<span class="text-[10px] px-1.5 py-0.5 rounded-full bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300">
										Default
									</span>
								{/if}
							</div>
							<span class="text-xs text-gray-500 dark:text-gray-400 truncate block">
								{account.email}
							</span>
							<span class="text-xs text-gray-400 dark:text-gray-500">
								{getProviderName(account.providerType)}
							</span>
						</div>

						<!-- Selected Check -->
						{#if account.id === active?.id}
							<svg class="w-5 h-5 text-green-500 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
							</svg>
						{/if}
					</button>
				{/each}

				<div class="my-2 border-t border-gray-200 dark:border-gray-700" />
			{/if}

			<!-- Actions -->
			<button
				on:click={handleAddAccount}
				class="w-full flex items-center gap-3 px-3 py-2 text-left transition-colors
				       hover:bg-gray-50 dark:hover:bg-gray-800
				       focus:outline-none focus-visible:bg-gray-50 dark:focus-visible:bg-gray-800"
			>
				<div class="w-8 h-8 rounded-full flex items-center justify-center bg-blue-100 dark:bg-blue-900">
					<svg class="w-5 h-5 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
					</svg>
				</div>
				<span class="text-sm font-medium text-blue-600 dark:text-blue-400">
					Add Account
				</span>
			</button>

			{#if accounts.length > 0}
				<button
					on:click={handleManage}
					class="w-full flex items-center gap-3 px-3 py-2 text-left transition-colors
					       hover:bg-gray-50 dark:hover:bg-gray-800
					       focus:outline-none focus-visible:bg-gray-50 dark:focus-visible:bg-gray-800"
				>
					<div class="w-8 h-8 rounded-full flex items-center justify-center bg-gray-100 dark:bg-gray-800">
						<svg class="w-5 h-5 text-gray-500 dark:text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
						</svg>
					</div>
					<span class="text-sm text-gray-600 dark:text-gray-300">
						Manage Accounts
					</span>
				</button>
			{/if}
		</div>
	{/if}
</div>
