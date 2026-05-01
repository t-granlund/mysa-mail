<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import Modal from '$lib/components/ui/Modal.svelte';
	import Button from '$lib/components/ui/Button.svelte';
	import { providerInfo, type ProviderType } from '$lib/stores/accounts';

	export let open = false;

	const dispatch = createEventDispatcher<{
		close: void;
		select: { provider: ProviderType };
		iCloudSubmit: { email: string; password: string };
	}>();

	let selectedProvider: ProviderType | null = null;
	let iCloudEmail = '';
	let iCloudPassword = '';
	let isSubmitting = false;
	let error = '';

	const providers: { type: ProviderType; name: string; description: string }[] = [
		{
			type: 'microsoft',
			name: 'Microsoft 365',
			description: 'Outlook, Hotmail, Office 365, and work accounts'
		},
		{
			type: 'google',
			name: 'Google Gmail',
			description: 'Personal Gmail and Google Workspace accounts'
		},
		{
			type: 'apple',
			name: 'Apple iCloud',
			description: 'iCloud Mail with app-specific password'
		}
	];

	function handleClose() {
		selectedProvider = null;
		iCloudEmail = '';
		iCloudPassword = '';
		error = '';
		open = false;
		dispatch('close');
	}

	function selectProvider(provider: ProviderType) {
		if (provider === 'apple') {
			selectedProvider = provider;
		} else {
			// For Microsoft/Google, trigger OAuth flow
			dispatch('select', { provider });
			handleClose();
		}
	}

	async function submitiCloud() {
		if (!iCloudEmail || !iCloudPassword) {
			error = 'Please enter both email and app-specific password';
			return;
		}

		isSubmitting = true;
		error = '';

		try {
			dispatch('iCloudSubmit', { email: iCloudEmail, password: iCloudPassword });
			handleClose();
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to add account';
		} finally {
			isSubmitting = false;
		}
	}

	function goBack() {
		selectedProvider = null;
		error = '';
	}

	function getProviderIcon(type: ProviderType): string {
		return providerInfo[type]?.icon || '';
	}

	function getProviderColor(type: ProviderType): string {
		return providerInfo[type]?.color || '#666';
	}

	$: modalTitle = selectedProvider === 'apple' ? 'Connect iCloud' : 'Add Account';
</script>

<Modal {open} title={modalTitle} on:close={handleClose}>
	{#if selectedProvider === 'apple'}
		<!-- iCloud Form -->
		<div class="space-y-4">
			<button
				on:click={goBack}
				class="flex items-center gap-1 text-sm text-spruce-deep-500 dark:text-spruce-deep-400 hover:text-spruce-deep dark:hover:text-paper-cream transition-colors"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M15 19l-7-7 7-7"
					/>
				</svg>
				Back to providers
			</button>

			<div
				class="p-4 rounded-lg bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800"
			>
				<p class="text-sm text-amber-800 dark:text-amber-200">
					<strong>Note:</strong> Apple requires an app-specific password for third-party apps.
					<a
						href="https://support.apple.com/en-us/HT204397"
						target="_blank"
						rel="noopener noreferrer"
						class="underline hover:no-underline"
					>
						Learn how to create one →
					</a>
				</p>
			</div>

			{#if error}
				<div
					class="p-3 rounded-lg bg-ember-coral-50 dark:bg-ember-coral-900/20 border border-ember-coral-200 dark:border-ember-coral-800"
				>
					<p class="text-sm text-ember-coral-700 dark:text-ember-coral-300">{error}</p>
				</div>
			{/if}

			<div class="space-y-3">
				<div>
					<label
						for="icloud-email"
						class="block text-sm font-medium text-spruce-deep dark:text-paper-cream mb-1"
					>
						Apple ID Email
					</label>
					<input
						id="icloud-email"
						type="email"
						bind:value={iCloudEmail}
						placeholder="your.email@icloud.com"
						class="w-full px-3 py-2 rounded-lg border border-paper-cream-300 dark:border-spruce-deep-600
						       bg-white dark:bg-spruce-deep-800 text-spruce-deep dark:text-paper-cream
						       focus:outline-none focus:ring-2 focus:ring-nordic-sage focus:border-transparent
						       placeholder:text-spruce-deep-400 dark:placeholder:text-spruce-deep-500"
					/>
				</div>

				<div>
					<label
						for="icloud-password"
						class="block text-sm font-medium text-spruce-deep dark:text-paper-cream mb-1"
					>
						App-Specific Password
					</label>
					<input
						id="icloud-password"
						type="password"
						bind:value={iCloudPassword}
						placeholder="xxxx-xxxx-xxxx-xxxx"
						class="w-full px-3 py-2 rounded-lg border border-paper-cream-300 dark:border-spruce-deep-600
						       bg-white dark:bg-spruce-deep-800 text-spruce-deep dark:text-paper-cream
						       focus:outline-none focus:ring-2 focus:ring-nordic-sage focus:border-transparent
						       placeholder:text-spruce-deep-400 dark:placeholder:text-spruce-deep-500"
					/>
				</div>
			</div>

			<!-- iCloud footer buttons inside the form -->
			<div
				class="flex items-center justify-end gap-3 pt-4 border-t border-paper-cream-200 dark:border-spruce-deep-700"
			>
				<Button variant="secondary" on:click={handleClose}>Cancel</Button>
				<Button variant="primary" loading={isSubmitting} on:click={submitiCloud}>
					Connect iCloud
				</Button>
			</div>
		</div>
	{:else}
		<!-- Provider Selection -->
		<div class="space-y-3">
			<p class="text-sm text-spruce-deep-600 dark:text-spruce-deep-300">
				Choose an email provider to connect:
			</p>

			{#each providers as provider}
				<button
					on:click={() => selectProvider(provider.type)}
					class="w-full flex items-center gap-4 p-4 rounded-lg border border-paper-cream-300 dark:border-spruce-deep-600
					       hover:border-nordic-sage-400 dark:hover:border-nordic-sage-600
					       hover:bg-paper-cream-50 dark:hover:bg-spruce-deep-800
					       focus:outline-none focus-visible:ring-2 focus-visible:ring-nordic-sage
					       transition-colors"
				>
					<!-- Provider Icon -->
					<div
						class="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0"
						style="background-color: {getProviderColor(provider.type)}15"
					>
						<svg class="w-7 h-7" viewBox="0 0 24 24" fill={getProviderColor(provider.type)}>
							<path d={getProviderIcon(provider.type)} />
						</svg>
					</div>

					<!-- Provider Info -->
					<div class="flex-1 text-left">
						<span class="block text-base font-medium text-spruce-deep dark:text-paper-cream">
							{provider.name}
						</span>
						<span class="block text-sm text-spruce-deep-500 dark:text-spruce-deep-400">
							{provider.description}
						</span>
					</div>

					<!-- Arrow -->
					<svg
						class="w-5 h-5 text-spruce-deep-400 flex-shrink-0"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M9 5l7 7-7 7"
						/>
					</svg>
				</button>
			{/each}

			<!-- Provider selection footer -->
			<div
				class="flex items-center justify-end gap-3 pt-4 border-t border-paper-cream-200 dark:border-spruce-deep-700"
			>
				<Button variant="secondary" on:click={handleClose}>Cancel</Button>
			</div>
		</div>
	{/if}
</Modal>
