<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fade, scale } from 'svelte/transition';

	export let open = false;

	const dispatch = createEventDispatcher<{
		select: { provider: 'microsoft' | 'google' | 'apple' };
		iCloudSubmit: { email: string; password: string };
		close: void;
	}>();

	let selectedProvider: 'microsoft' | 'google' | 'apple' | null = null;
	let iCloudEmail = '';
	let iCloudPassword = '';
	let isSubmitting = false;
	let error: string | null = null;

	const providers = [
		{
			id: 'microsoft' as const,
			name: 'Microsoft 365',
			description: 'Outlook, Hotmail, Live, or Office 365',
			icon: 'M0 0h11.377v11.372H0zm12.623 0H24v11.372H12.623zM0 12.623h11.377V24H0zm12.623 0H24V24H12.623z',
			color: '#00a4ef'
		},
		{
			id: 'google' as const,
			name: 'Google',
			description: 'Gmail or Google Workspace',
			icon: 'M24 5.457v13.909c0 .904-.732 1.636-1.636 1.636h-3.819V11.73L12 16.64l-6.545-4.91v9.273H1.636A1.636 1.636 0 0 1 0 19.366V5.457c0-2.023 2.309-3.178 3.927-1.964L5.455 4.64 12 9.548l6.545-4.91 1.528-1.145C21.69 2.28 24 3.434 24 5.457z',
			color: '#ea4335'
		},
		{
			id: 'apple' as const,
			name: 'iCloud',
			description: 'Apple iCloud Mail',
			icon: 'M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701',
			color: '#000000'
		}
	];

	function selectProvider(provider: 'microsoft' | 'google' | 'apple') {
		error = null;
		if (provider === 'apple') {
			selectedProvider = provider;
		} else {
			// For OAuth providers, dispatch immediately
			dispatch('select', { provider });
			close();
		}
	}

	function handleiCloudSubmit() {
		error = null;
		if (!iCloudEmail || !iCloudPassword) {
			error = 'Please enter both email and app password';
			return;
		}
		isSubmitting = true;
		dispatch('iCloudSubmit', { email: iCloudEmail, password: iCloudPassword });
		isSubmitting = false;
	}

	function close() {
		selectedProvider = null;
		iCloudEmail = '';
		iCloudPassword = '';
		error = null;
		open = false;
		dispatch('close');
	}

	function handleBackdropClick(event: MouseEvent) {
		if (event.target === event.currentTarget) {
			close();
		}
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			close();
		}
	}
</script>

<svelte:window on:keydown={open ? handleKeydown : undefined} />

{#if open}
	<!-- Modal Backdrop -->
	<div
		class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50"
		transition:fade={{ duration: 150 }}
		on:click={handleBackdropClick}
		role="dialog"
		aria-modal="true"
		aria-labelledby="add-account-title"
	>
		<!-- Modal Content -->
		<div
			class="bg-white dark:bg-gray-900 rounded-2xl shadow-xl max-w-md w-full overflow-hidden"
			transition:scale={{ duration: 150, start: 0.95 }}
		>
			<!-- Header -->
			<div class="px-6 py-4 border-b border-gray-200 dark:border-gray-800">
				<div class="flex items-center justify-between">
					<h2 id="add-account-title" class="text-lg font-semibold text-gray-900 dark:text-white">
						{selectedProvider === 'apple' ? 'Add iCloud Account' : 'Add Account'}
					</h2>
					<button
						on:click={close}
						class="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 transition-colors"
						aria-label="Close modal"
					>
						<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
						</svg>
					</button>
				</div>
			</div>

			<!-- Content -->
			<div class="p-6">
				{#if selectedProvider === 'apple'}
					<!-- iCloud Form -->
					<div class="space-y-4">
						<div>
							<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
								iCloud Email
							</label>
							<input
								type="email"
								bind:value={iCloudEmail}
								placeholder="your.name@icloud.com"
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-700 rounded-lg
								       focus:outline-none focus:ring-2 focus:ring-blue-500
								       bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
							/>
						</div>

						<div>
							<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
								App-Specific Password
							</label>
							<input
								type="password"
								bind:value={iCloudPassword}
								placeholder="xxxx-xxxx-xxxx-xxxx"
								class="w-full px-3 py-2 border border-gray-300 dark:border-gray-700 rounded-lg
								       focus:outline-none focus:ring-2 focus:ring-blue-500
								       bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
							/>
							<p class="mt-1 text-xs text-gray-500 dark:text-gray-400">
								Generate an app-specific password from your 
								<a href="https://appleid.apple.com" target="_blank" rel="noopener" class="text-blue-600 hover:underline">
									Apple ID settings
								</a>
							</p>
						</div>

						{#if error}
							<div class="text-sm text-red-600 dark:text-red-400">
								{error}
							</div>
						{/if}

						<div class="flex gap-3 pt-2">
							<button
								on:click={() => selectedProvider = null}
								class="flex-1 px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300
								       border border-gray-300 dark:border-gray-700 rounded-lg
								       hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
							>
								Back
							</button>
							<button
								on:click={handleiCloudSubmit}
								disabled={isSubmitting}
								class="flex-1 px-4 py-2 text-sm font-medium text-white
								       bg-blue-600 rounded-lg hover:bg-blue-700
								       disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
							>
								{isSubmitting ? 'Connecting...' : 'Connect Account'}
							</button>
						</div>
					</div>
				{:else}
					<!-- Provider Selection -->
					<div class="space-y-3">
						<p class="text-sm text-gray-600 dark:text-gray-400 mb-4">
							Choose your email provider to connect a new account:
						</p>

						{#each providers as provider}
							<button
								on:click={() => selectProvider(provider.id)}
								class="w-full flex items-center gap-4 p-4 rounded-xl border border-gray-200 dark:border-gray-700
								       hover:border-blue-500 dark:hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-900/20
								       transition-colors text-left"
							>
								<div
									class="w-10 h-10 rounded-full flex items-center justify-center"
									style="background-color: {provider.color}20"
								>
									<svg class="w-6 h-6" viewBox="0 0 24 24" fill={provider.color}>
										<path d={provider.icon} />
									</svg>
								</div>
								<div>
									<div class="font-medium text-gray-900 dark:text-white">
										{provider.name}
									</div>
									<div class="text-sm text-gray-500 dark:text-gray-400">
										{provider.description}
									</div>
								</div>
								<svg class="w-5 h-5 text-gray-400 ml-auto" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
								</svg>
							</button>
						{/each}
					</div>
				{/if}
			</div>
		</div>
	</div>
{/if}
