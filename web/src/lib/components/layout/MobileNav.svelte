<script lang="ts">
	import { page } from '$app/stores';
	import { navigationStore, isMobile } from '$lib/stores/navigation';
	import { triageQueueLength } from '$lib/stores';
	import { Icon } from '$lib/components/ui';

	$: currentPath = $page.url.pathname;

	const navItems = [
		{ href: '/', icon: 'Inbox', label: 'Inbox', match: (p: string) => p === '/' },
		{
			href: '/triage',
			icon: 'Zap',
			label: 'Triage',
			badge: true,
			match: (p: string) => p === '/triage'
		},
		{
			href: '/buckets',
			icon: 'Folder',
			label: 'Groves',
			match: (p: string) => p.startsWith('/buckets')
		},
		{ href: '/search', icon: 'Search', label: 'Search', match: (p: string) => p === '/search' },
		{ id: 'more', icon: 'Menu', label: 'More', action: 'sidebar' }
	];

	function handleClick(item: (typeof navItems)[0]) {
		if (item.id === 'more') {
			navigationStore.openSidebar();
		}
	}

	function isActive(item: (typeof navItems)[0]): boolean {
		if (!item.match) return false;
		return item.match(currentPath);
	}
</script>

{#if $isMobile}
	<nav class="mobile-nav" aria-label="Mobile navigation">
		{#each navItems as item}
			{#if item.href}
				<a
					href={item.href}
					class="nav-item"
					class:active={isActive(item)}
					aria-current={isActive(item) ? 'page' : undefined}
				>
					<span class="nav-icon">
						<Icon name={item.icon} size={22} strokeWidth={1.5} />
						{#if item.badge && $triageQueueLength > 0}
							<span class="badge">{$triageQueueLength > 99 ? '99+' : $triageQueueLength}</span>
						{/if}
					</span>
					<span class="nav-label">{item.label}</span>
				</a>
			{:else}
				<button class="nav-item" on:click={() => handleClick(item)} aria-label={item.label}>
					<span class="nav-icon"><Icon name={item.icon} size={22} strokeWidth={1.5} /></span>
					<span class="nav-label">{item.label}</span>
				</button>
			{/if}
		{/each}
	</nav>
{/if}

<style>
	.mobile-nav {
		position: fixed;
		bottom: 0;
		left: 0;
		right: 0;
		z-index: 50;
		display: flex;
		align-items: stretch;
		justify-content: space-around;
		height: 64px;
		padding-bottom: env(safe-area-inset-bottom, 0);
		background: var(--color-bg-primary, #ffffff);
		border-top: 1px solid var(--color-border, #e5e7eb);
		box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.04);
	}

	.nav-item {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 2px;
		flex: 1;
		min-width: 64px;
		min-height: 44px;
		padding: 6px 4px;
		background: none;
		border: none;
		cursor: pointer;
		text-decoration: none;
		color: var(--color-text-muted, #6b7280);
		transition: color 0.15s ease;
		-webkit-tap-highlight-color: transparent;
	}

	.nav-item:active {
		background: var(--color-bg-secondary, #f3f4f6);
	}

	.nav-item.active {
		color: var(--color-accent-blue, #3b82f6);
	}

	.nav-icon {
		position: relative;
		font-size: 1.375rem;
		line-height: 1;
	}

	.badge {
		position: absolute;
		top: -6px;
		right: -10px;
		min-width: 16px;
		height: 16px;
		padding: 0 4px;
		font-size: 0.625rem;
		font-weight: 600;
		line-height: 16px;
		text-align: center;
		color: white;
		background: var(--color-accent-red, #ef4444);
		border-radius: 8px;
	}

	.nav-label {
		font-size: 0.6875rem;
		font-weight: 500;
		line-height: 1.2;
	}

	/* Dark mode */
	:global(.dark) .mobile-nav {
		background: #171717;
		border-color: #27272a;
		box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.3);
	}

	:global(.dark) .nav-item {
		color: #71717a;
	}

	:global(.dark) .nav-item.active {
		color: #3b82f6;
	}

	:global(.dark) .nav-item:active {
		background: #262626;
	}
</style>
