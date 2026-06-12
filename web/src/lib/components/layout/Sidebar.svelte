<script lang="ts">
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';
	import { browser } from '$app/environment';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { fade, fly } from 'svelte/transition';
	import { navigationStore, sidebarCollapsed } from '$lib/stores/navigation';
	import { unreadCounts } from '$lib/stores';
	import type { StorageBucket } from '$lib/types/api';
	import { Icon } from '$lib/components/ui';
	import type { IconName } from '$lib/components/ui/Icon.svelte';

	// Navigation item types
	interface BaseNavItem {
		href: string;
		label: string;
		icon: IconName;
		color?: string;
	}

	interface InboxNavItem extends BaseNavItem {
		badge: string | null;
	}

	interface BucketNavItem extends BaseNavItem {
		bucket: StorageBucket;
	}

	export let collapsed = false;
	export let isMobileOverlay = false;
	export let isOpen = false;

	const dispatch = createEventDispatcher<{ close: void }>();

	// Swipe to close tracking
	let touchStartX = 0;
	let touchCurrentX = 0;
	let isSwiping = false;
	let sidebarEl: HTMLElement;
	const SWIPE_THRESHOLD = 80;

	// Navigation items organized by section
	const inboxSection: InboxNavItem[] = [
		{ href: '/', label: 'Dashboard', icon: 'Home', badge: null },
		{ href: '/today', label: 'Today', icon: 'Calendar', badge: null },
		{ href: '/inbox', label: 'Inbox', icon: 'Inbox', badge: 'inbox' },
		{ href: '/triage', label: 'Needs Attention', icon: 'Sparkles', badge: 'triage' }
	];

	const bucketSection: BucketNavItem[] = [
		{
			href: '/buckets/work-primary',
			label: 'Work Primary',
			icon: 'Building2',
			bucket: 'work_primary',
			color: 'text-bucket-primary'
		},
		{
			href: '/buckets/work_brand_a',
			label: 'Work Brand A',
			icon: 'Store',
			bucket: 'work_brand_a',
			color: 'text-bucket-secondary'
		},
		{
			href: '/buckets/work-brand-b',
			label: 'Lash Lounge',
			icon: 'Eye',
			bucket: 'work_brand_b',
			color: 'text-bucket-tertiary'
		},
		{
			href: '/buckets/work_brand_c',
			label: 'Work Brand C',
			icon: 'Scissors',
			bucket: 'work_brand_c',
			color: 'text-bucket-quaternary'
		}
	];

	const categorySection: BucketNavItem[] = [
		{
			href: '/buckets/subscriptions',
			label: 'Subscriptions',
			icon: 'Newspaper',
			bucket: 'subscriptions_review'
		},
		{
			href: '/buckets/automations',
			label: 'Automations',
			icon: 'Bot',
			bucket: 'automations_needs_review'
		},
		{ href: '/buckets/receipts', label: 'Receipts', icon: 'Receipt', bucket: 'receipts_invoices' }
	];

	const settingsSection: BaseNavItem[] = [
		{ href: '/rules', label: 'Rules', icon: 'FileText' },
		{ href: '/subscriptions', label: 'Subscription Manager', icon: 'Mail' },
		{ href: '/groups', label: 'Groups', icon: 'Users' },
		{ href: '/changelog', label: 'Change Log', icon: 'ScrollText' },
		{ href: '/launch', label: 'Launch Guide', icon: 'Zap' }
	];

	$: currentPath = $page.url.pathname;
	$: showCollapsed = collapsed && !isMobileOverlay;

	function isActive(href: string): boolean {
		if (href === '/') return currentPath === '/';
		if (href === '/buckets') return currentPath === '/buckets';
		return currentPath.startsWith(href);
	}

	function getUnreadCount(bucket?: StorageBucket): number {
		if (!bucket) return 0;
		return $unreadCounts[bucket] ?? 0;
	}

	function handleToggle() {
		if (isMobileOverlay) {
			dispatch('close');
		} else {
			navigationStore.toggleSidebar();
		}
	}

	function handleNavClick(href: string) {
		if (isMobileOverlay) {
			dispatch('close');
		}
	}

	function handleBackdropClick() {
		dispatch('close');
	}

	// Touch handlers for swipe-to-close
	function handleTouchStart(event: TouchEvent) {
		if (!isMobileOverlay) return;
		touchStartX = event.touches[0].clientX;
		touchCurrentX = touchStartX;
		isSwiping = true;
	}

	function handleTouchMove(event: TouchEvent) {
		if (!isSwiping) return;
		touchCurrentX = event.touches[0].clientX;

		const delta = touchCurrentX - touchStartX;
		if (delta < 0 && sidebarEl) {
			const translateX = Math.max(delta, -300);
			sidebarEl.style.transform = `translateX(${translateX}px)`;
		}
	}

	function handleTouchEnd() {
		if (!isSwiping) return;
		isSwiping = false;

		const delta = touchCurrentX - touchStartX;

		if (delta < -SWIPE_THRESHOLD) {
			dispatch('close');
		}

		if (sidebarEl) {
			sidebarEl.style.transform = '';
		}
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape' && isOpen) {
			dispatch('close');
		}
	}

	onMount(() => {
		if (browser && isMobileOverlay) {
			window.addEventListener('keydown', handleKeydown);
		}
	});

	onDestroy(() => {
		if (browser && isMobileOverlay) {
			window.removeEventListener('keydown', handleKeydown);
		}
	});
</script>

{#if isMobileOverlay}
	{#if isOpen}
		<!-- svelte-ignore a11y-no-static-element-interactions -->
		<div
			class="sidebar-backdrop"
			on:click={handleBackdropClick}
			on:keydown
			transition:fade={{ duration: 200 }}
		></div>

		<aside
			bind:this={sidebarEl}
			class="sidebar-mobile"
			role="dialog"
			aria-modal="true"
			aria-label="Main navigation"
			transition:fly={{ x: -300, duration: 250 }}
			on:touchstart={handleTouchStart}
			on:touchmove={handleTouchMove}
			on:touchend={handleTouchEnd}
		>
			<div class="sidebar-header">
				<div class="flex items-center gap-2">
					<Icon name="Mail" size={24} strokeWidth={1.5} class="text-accent-blue" />
					<span class="font-semibold text-text-primary dark:text-dark-text-primary">Mysa Mail</span>
				</div>
				<button class="close-btn" on:click={handleBackdropClick} aria-label="Close menu">
					<svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M6 18L18 6M6 6l12 12"
						/>
					</svg>
				</button>
			</div>

			<nav id="sidebar-nav" class="sidebar-nav" aria-label="Main navigation">
				<!-- Navigation Section -->
				<div>
					<h3
						class="px-4 mb-2 text-xs font-medium text-text-muted dark:text-dark-text-muted uppercase tracking-wider"
					>
						Navigation
					</h3>
					<ul class="space-y-1 px-2">
						{#each inboxSection as item}
							<li>
								<a
									href={item.href}
									on:click={() => handleNavClick(item.href)}
									class="nav-link"
									class:active={isActive(item.href)}
									aria-current={isActive(item.href) ? 'page' : undefined}
								>
									<Icon
										name={item.icon}
										size={18}
										strokeWidth={1.5}
										class="nav-icon {item.color || ''}"
									/>
									<span class="flex-1 truncate">{item.label}</span>
								</a>
							</li>
						{/each}
					</ul>
				</div>

				<!-- Buckets Section -->
				<div>
					<div class="flex items-center justify-between px-4 mb-2">
						<h3
							class="text-xs font-medium text-text-muted dark:text-dark-text-muted uppercase tracking-wider"
						>
							Groves
						</h3>
						<a
							href="/buckets"
							on:click={() => handleNavClick('/buckets')}
							class="text-xs text-accent-blue hover:text-accent-blue/80 transition-colors"
						>
							View all
						</a>
					</div>
					<ul class="space-y-1 px-2">
						{#each bucketSection as item}
							{@const count = getUnreadCount(item.bucket)}
							<li>
								<a
									href={item.href}
									on:click={() => handleNavClick(item.href)}
									class="nav-link"
									class:active={isActive(item.href)}
									aria-current={isActive(item.href) ? 'page' : undefined}
								>
									<Icon
										name={item.icon}
										size={18}
										strokeWidth={1.5}
										class="nav-icon {item.color || ''}"
									/>
									<span class="flex-1 truncate">{item.label}</span>
									{#if count > 0}
										<span class="nav-badge">{count}</span>
									{/if}
								</a>
							</li>
						{/each}
					</ul>
				</div>

				<!-- Categories Section -->
				<div>
					<h3
						class="px-4 mb-2 text-xs font-medium text-text-muted dark:text-dark-text-muted uppercase tracking-wider"
					>
						Categories
					</h3>
					<ul class="space-y-1 px-2">
						{#each categorySection as item}
							{@const count = getUnreadCount(item.bucket)}
							<li>
								<a
									href={item.href}
									on:click={() => handleNavClick(item.href)}
									class="nav-link"
									class:active={isActive(item.href)}
									aria-current={isActive(item.href) ? 'page' : undefined}
								>
									<Icon
										name={item.icon}
										size={18}
										strokeWidth={1.5}
										class="nav-icon {item.color || ''}"
									/>
									<span class="flex-1 truncate">{item.label}</span>
									{#if count > 0}
										<span class="nav-badge">{count}</span>
									{/if}
								</a>
							</li>
						{/each}
					</ul>
				</div>

				<!-- Settings Section -->
				<div>
					<h3
						class="px-4 mb-2 text-xs font-medium text-text-muted dark:text-dark-text-muted uppercase tracking-wider"
					>
						Settings
					</h3>
					<ul class="space-y-1 px-2">
						{#each settingsSection as item}
							<li>
								<a
									href={item.href}
									on:click={() => handleNavClick(item.href)}
									class="nav-link"
									class:active={isActive(item.href)}
									aria-current={isActive(item.href) ? 'page' : undefined}
								>
									<Icon
										name={item.icon}
										size={18}
										strokeWidth={1.5}
										class="nav-icon {item.color || ''}"
									/>
									<span class="flex-1 truncate">{item.label}</span>
								</a>
							</li>
						{/each}
					</ul>
				</div>
			</nav>

			<div class="swipe-hint">
				<span>← Swipe to close</span>
			</div>
		</aside>
	{/if}
{:else}
	<aside class="sidebar-desktop {showCollapsed ? 'collapsed' : ''}" aria-label="Sidebar">
		<!-- Spacer to align with TopBar height -->
		<div class="h-14 border-b border-bg-tertiary dark:border-dark-border"></div>

		<nav
			id="sidebar-nav"
			class="flex-1 overflow-y-auto py-4 space-y-6"
			aria-label="Main navigation"
		>
			<!-- Navigation Section -->
			<div>
				{#if !showCollapsed}
					<h3
						class="px-4 mb-2 text-xs font-medium text-text-muted dark:text-dark-text-muted uppercase tracking-wider"
					>
						Navigation
					</h3>
				{/if}
				<ul class="space-y-1 px-2">
					{#each inboxSection as item}
						<li>
							<a
								href={item.href}
								class="nav-link"
								class:active={isActive(item.href)}
								aria-current={isActive(item.href) ? 'page' : undefined}
								title={showCollapsed ? item.label : undefined}
							>
								<Icon
									name={item.icon}
									size={18}
									strokeWidth={1.5}
									class="nav-icon {item.color || ''}"
								/>
								{#if !showCollapsed}
									<span class="flex-1 truncate">{item.label}</span>
								{/if}
							</a>
						</li>
					{/each}
				</ul>
			</div>

			<!-- Buckets Section -->
			<div>
				{#if !showCollapsed}
					<div class="flex items-center justify-between px-4 mb-2">
						<h3
							class="text-xs font-medium text-text-muted dark:text-dark-text-muted uppercase tracking-wider"
						>
							Groves
						</h3>
						<a
							href="/buckets"
							class="text-xs text-accent-blue hover:text-accent-blue/80 transition-colors"
						>
							View all
						</a>
					</div>
				{/if}
				<ul class="space-y-1 px-2">
					{#each bucketSection as item}
						{@const count = getUnreadCount(item.bucket)}
						<li>
							<a
								href={item.href}
								class="nav-link"
								class:active={isActive(item.href)}
								aria-current={isActive(item.href) ? 'page' : undefined}
								title={showCollapsed ? item.label : undefined}
							>
								<Icon
									name={item.icon}
									size={18}
									strokeWidth={1.5}
									class="nav-icon {item.color || ''}"
								/>
								{#if !showCollapsed}
									<span class="flex-1 truncate">{item.label}</span>
									{#if count > 0}
										<span class="nav-badge">{count}</span>
									{/if}
								{/if}
							</a>
						</li>
					{/each}
				</ul>
			</div>

			<!-- Categories Section -->
			<div>
				{#if !showCollapsed}
					<h3
						class="px-4 mb-2 text-xs font-medium text-text-muted dark:text-dark-text-muted uppercase tracking-wider"
					>
						Categories
					</h3>
				{/if}
				<ul class="space-y-1 px-2">
					{#each categorySection as item}
						{@const count = getUnreadCount(item.bucket)}
						<li>
							<a
								href={item.href}
								class="nav-link"
								class:active={isActive(item.href)}
								aria-current={isActive(item.href) ? 'page' : undefined}
								title={showCollapsed ? item.label : undefined}
							>
								<Icon
									name={item.icon}
									size={18}
									strokeWidth={1.5}
									class="nav-icon {item.color || ''}"
								/>
								{#if !showCollapsed}
									<span class="flex-1 truncate">{item.label}</span>
									{#if count > 0}
										<span class="nav-badge">{count}</span>
									{/if}
								{/if}
							</a>
						</li>
					{/each}
				</ul>
			</div>

			<!-- Settings Section -->
			<div>
				{#if !showCollapsed}
					<h3
						class="px-4 mb-2 text-xs font-medium text-text-muted dark:text-dark-text-muted uppercase tracking-wider"
					>
						Settings
					</h3>
				{/if}
				<ul class="space-y-1 px-2">
					{#each settingsSection as item}
						<li>
							<a
								href={item.href}
								class="nav-link"
								class:active={isActive(item.href)}
								aria-current={isActive(item.href) ? 'page' : undefined}
								title={showCollapsed ? item.label : undefined}
							>
								<Icon
									name={item.icon}
									size={18}
									strokeWidth={1.5}
									class="nav-icon {item.color || ''}"
								/>
								{#if !showCollapsed}
									<span class="flex-1 truncate">{item.label}</span>
								{/if}
							</a>
						</li>
					{/each}
				</ul>
			</div>
		</nav>

		<div class="border-t border-bg-tertiary dark:border-dark-border p-2">
			<button
				on:click={handleToggle}
				class="w-full flex items-center justify-center gap-2 px-2 py-2 rounded-lg
					   text-text-muted dark:text-dark-text-muted hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary hover:text-text-primary dark:hover:text-dark-text-primary transition-colors"
				aria-label={showCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
				title="Toggle sidebar ([)"
			>
				<svg
					class="w-5 h-5 transition-transform {showCollapsed ? 'rotate-180' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M11 19l-7-7 7-7m8 14l-7-7 7-7"
					/>
				</svg>
				{#if !showCollapsed}
					<span class="text-sm">Collapse</span>
				{/if}
			</button>
		</div>
	</aside>
{/if}

<style>
	.sidebar-desktop {
		display: flex;
		flex-direction: column;
		height: 100%;
		width: 15rem;
		background: white;
		border-right: 1px solid #eeeeee;
		transition: width 0.2s ease;
	}

	.sidebar-desktop.collapsed {
		width: 4rem;
	}

	.sidebar-backdrop {
		position: fixed;
		inset: 0;
		z-index: 60;
		background: rgba(0, 0, 0, 0.5);
		backdrop-filter: blur(4px);
		-webkit-tap-highlight-color: transparent;
	}

	.sidebar-mobile {
		position: fixed;
		top: 0;
		left: 0;
		bottom: 0;
		z-index: 70;
		width: 280px;
		max-width: 85vw;
		background: white;
		display: flex;
		flex-direction: column;
		box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
		touch-action: pan-y;
	}

	.sidebar-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0 1rem;
		height: 3.5rem;
		border-bottom: 1px solid #eeeeee;
	}

	.close-btn {
		width: 44px;
		height: 44px;
		display: flex;
		align-items: center;
		justify-content: center;
		margin-right: -0.5rem;
		border-radius: 0.5rem;
		color: #666666;
		background: none;
		border: none;
		cursor: pointer;
		-webkit-tap-highlight-color: transparent;
	}

	.close-btn:active {
		background: #f5f5f5;
	}

	.sidebar-nav {
		flex: 1;
		overflow-y: auto;
		padding: 1rem 0;
		display: flex;
		flex-direction: column;
		gap: 1.5rem;
	}

	.swipe-hint {
		padding: 0.75rem 1rem;
		text-align: center;
		font-size: 0.75rem;
		color: #999999;
		border-top: 1px solid #eeeeee;
	}

	.nav-link {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		padding: 0.625rem 0.5rem;
		min-height: 44px;
		border-radius: 0.5rem;
		color: #666666;
		text-decoration: none;
		transition:
			background 0.15s,
			color 0.15s;
		-webkit-tap-highlight-color: transparent;
	}

	.nav-link:hover {
		background: #f5f5f5;
		color: #1a1a1a;
	}

	.nav-link:active {
		background: #eeeeee;
	}

	.nav-link.active {
		background: rgba(59, 130, 246, 0.1);
		color: #3b82f6;
	}

	:global(.nav-icon) {
		font-size: 1.125rem;
		flex-shrink: 0;
		line-height: 1;
	}

	.nav-badge {
		padding: 0.125rem 0.375rem;
		font-size: 0.75rem;
		font-weight: 500;
		background: #3b82f6;
		color: white;
		border-radius: 9999px;
	}

	:global(.dark) .sidebar-desktop {
		background: #171717;
		border-color: #27272a;
	}

	:global(.dark) .sidebar-backdrop {
		background: rgba(0, 0, 0, 0.7);
	}

	:global(.dark) .sidebar-mobile {
		background: #171717;
		box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
	}

	:global(.dark) .sidebar-header {
		border-color: #27272a;
	}

	:global(.dark) .close-btn {
		color: #a1a1aa;
	}

	:global(.dark) .close-btn:active {
		background: #262626;
	}

	:global(.dark) .swipe-hint {
		color: #71717a;
		border-color: #27272a;
	}

	:global(.dark) .nav-link {
		color: #a1a1aa;
	}

	:global(.dark) .nav-link:hover {
		background: #262626;
		color: #fafafa;
	}

	:global(.dark) .nav-link:active {
		background: #27272a;
	}

	:global(.dark) .nav-link.active {
		background: rgba(59, 130, 246, 0.1);
		color: #3b82f6;
	}
</style>
