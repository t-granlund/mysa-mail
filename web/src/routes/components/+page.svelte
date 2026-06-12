<script lang="ts">
	import {
		Button,
		IconButton,
		Badge,
		Card,
		Toast,
		Modal,
		Dropdown,
		Checkbox,
		Tabs,
		ConfidenceMeter
	} from '$lib/components/ui';
	import type { DropdownItem, Tab, ToastType, BucketId } from '$types';

	// Demo state
	let loading = false;
	let showModal = false;
	let showDangerModal = false;
	let showToast = false;
	let toastType: ToastType = 'success';

	let dropdownValue = '';
	let multiDropdownValue: string[] = [];

	let checked = false;
	let indeterminate = true;

	let activeTab = 'inbox';

	const dropdownItems = [
		{ id: 'inbox', label: 'Inbox' },
		{ id: 'sent', label: 'Sent' },
		{ id: 'drafts', label: 'Drafts' },
		{ id: 'trash', label: 'Trash', disabled: true }
	];

	const tabs: Tab[] = [
		{ id: 'inbox', label: 'Inbox', badge: 12 },
		{ id: 'review', label: 'Needs Review', badge: 3 },
		{ id: 'archive', label: 'Archive' },
		{ id: 'settings', label: 'Settings', disabled: true }
	];

	const buckets: BucketId[] = [
		'workPrimary',
		'work_brand_a',
		'workBrandB',
		'work_brand_c',
		'automations',
		'receipts'
	];

	function simulateLoading() {
		loading = true;
		setTimeout(() => (loading = false), 2000);
	}

	function triggerToast(type: typeof toastType) {
		toastType = type;
		showToast = true;
	}
</script>

<svelte:head>
	<title>Component Library | Mysa Mail</title>
</svelte:head>

<main class="max-w-4xl mx-auto px-4 py-6 sm:px-6 md:p-8 space-y-12">
	<header>
		<h1 class="text-2xl sm:text-3xl font-bold text-text-primary mb-2">Component Library</h1>
		<p class="text-text-secondary text-sm sm:text-base">
			Mysa Mail UI components built with Tailwind CSS
		</p>
	</header>

	<!-- Buttons -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Buttons</h2>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			<Button variant="primary">Primary</Button>
			<Button variant="secondary">Secondary</Button>
			<Button variant="ghost">Ghost</Button>
			<Button variant="danger">Danger</Button>
		</div>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			<Button size="sm">Small</Button>
			<Button size="md">Medium</Button>
			<Button size="lg">Large</Button>
		</div>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			<Button {loading} on:click={simulateLoading}>Click to Load</Button>
			<Button disabled>Disabled</Button>
		</div>
	</section>

	<!-- Icon Buttons -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Icon Buttons</h2>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			<IconButton tooltip="Archive">
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
					/>
				</svg>
			</IconButton>
			<IconButton tooltip="Delete" variant="danger">
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
					/>
				</svg>
			</IconButton>
			<IconButton tooltip="Settings" variant="secondary">
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
					/>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
					/>
				</svg>
			</IconButton>
		</div>
	</section>

	<!-- Badges -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Badges</h2>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			<Badge variant="urgent">Urgent</Badge>
			<Badge variant="action">Action Required</Badge>
			<Badge variant="fyi">FYI</Badge>
			<Badge variant="default">Default</Badge>
		</div>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			{#each buckets as bucket}
				<Badge variant={bucket}>{bucket}</Badge>
			{/each}
		</div>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			<Badge size="sm">Small</Badge>
			<Badge size="md">Medium</Badge>
			<Badge size="lg">Large</Badge>
		</div>
	</section>

	<!-- Cards -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Cards</h2>
		<div class="grid grid-cols-1 md:grid-cols-3 gap-4">
			<Card>
				<p class="text-text-secondary">Default card with content.</p>
			</Card>
			<Card hoverable>
				<p class="text-text-secondary">Hoverable card - try hovering!</p>
			</Card>
			<Card selected>
				<p class="text-text-secondary">Selected card state.</p>
			</Card>
		</div>
	</section>

	<!-- Confidence Meter -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Confidence Meter</h2>
		<Card>
			<div class="space-y-4">
				<div>
					<p class="text-sm text-text-secondary mb-2">Low confidence (&lt; 70%)</p>
					<ConfidenceMeter confidence={45} />
				</div>
				<div>
					<p class="text-sm text-text-secondary mb-2">Medium confidence (70-90%)</p>
					<ConfidenceMeter confidence={78} />
				</div>
				<div>
					<p class="text-sm text-text-secondary mb-2">High confidence (> 90%)</p>
					<ConfidenceMeter confidence={95} />
				</div>
			</div>
		</Card>
	</section>

	<!-- Dropdown -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Dropdown</h2>
		<div class="grid grid-cols-1 md:grid-cols-2 gap-4">
			<div>
				<p class="text-sm text-text-secondary mb-2">Single select</p>
				<Dropdown
					items={dropdownItems}
					bind:selected={dropdownValue}
					placeholder="Choose folder..."
				/>
			</div>
			<div>
				<p class="text-sm text-text-secondary mb-2">Multi select</p>
				<Dropdown
					items={dropdownItems}
					bind:selected={multiDropdownValue}
					multiSelect
					placeholder="Choose folders..."
				/>
			</div>
		</div>
	</section>

	<!-- Checkbox -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Checkbox</h2>
		<div class="flex flex-wrap gap-4 sm:gap-6">
			<Checkbox bind:checked label="Normal checkbox" />
			<Checkbox bind:indeterminate label="Indeterminate" />
			<Checkbox disabled label="Disabled" />
			<Checkbox checked disabled label="Checked & Disabled" />
		</div>
	</section>

	<!-- Tabs -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Tabs</h2>
		<Tabs {tabs} bind:activeTab>
			{#if activeTab === 'inbox'}
				<Card><p>Inbox content goes here</p></Card>
			{:else if activeTab === 'review'}
				<Card><p>Review content goes here</p></Card>
			{:else if activeTab === 'archive'}
				<Card><p>Archive content goes here</p></Card>
			{:else if activeTab === 'settings'}
				<Card><p>Settings content goes here</p></Card>
			{/if}
		</Tabs>
	</section>

	<!-- Toasts -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Toasts</h2>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			<Button variant="secondary" on:click={() => triggerToast('success')}>Success Toast</Button>
			<Button variant="secondary" on:click={() => triggerToast('error')}>Error Toast</Button>
			<Button variant="secondary" on:click={() => triggerToast('info')}>Info Toast</Button>
			<Button variant="secondary" on:click={() => triggerToast('undo')}>Undo Toast</Button>
		</div>
		{#if showToast}
			<div class="fixed bottom-4 right-4 z-50">
				<Toast
					id="demo-toast"
					type={toastType}
					message="This is a {toastType} notification!"
					on:dismiss={() => (showToast = false)}
				/>
			</div>
		{/if}
	</section>

	<!-- Modal -->
	<section class="space-y-4">
		<h2 class="text-lg sm:text-xl font-semibold text-text-primary">Modal</h2>
		<div class="flex flex-wrap gap-2 sm:gap-3">
			<Button on:click={() => (showModal = true)}>Open Modal</Button>
			<Button variant="danger" on:click={() => (showDangerModal = true)}>Open Danger Modal</Button>
		</div>

		<Modal bind:open={showModal} title="Example Modal">
			<p class="text-text-secondary">
				This is a modal dialog. Press Escape or click outside to close. Focus is trapped inside the
				modal.
			</p>
			<svelte:fragment slot="footer">
				<Button variant="secondary" on:click={() => (showModal = false)}>Cancel</Button>
				<Button on:click={() => (showModal = false)}>Confirm</Button>
			</svelte:fragment>
		</Modal>

		<Modal bind:open={showDangerModal} title="Delete Email?" danger>
			<p class="text-text-secondary">
				Are you sure you want to delete this email? This action cannot be undone.
			</p>
			<svelte:fragment slot="footer">
				<Button variant="secondary" on:click={() => (showDangerModal = false)}>Cancel</Button>
				<Button variant="danger" on:click={() => (showDangerModal = false)}>Delete</Button>
			</svelte:fragment>
		</Modal>
	</section>

	<footer class="pt-8 border-t border-bg-tertiary">
		<a href="/" class="text-accent-blue hover:underline">← Back to Home</a>
	</footer>
</main>
