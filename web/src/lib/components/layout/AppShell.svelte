<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { browser } from '$app/environment';
	import { 
		navigationStore, 
		sidebarCollapsed, 
		sidebarOpen, 
		commandPaletteOpen,
		isMobile,
		isDesktop 
	} from '$lib/stores/navigation';
	import Sidebar from './Sidebar.svelte';
	import TopBar from './TopBar.svelte';
	import StatusBar from './StatusBar.svelte';
	import CommandPalette from './CommandPalette.svelte';
	import MobileNav from './MobileNav.svelte';
	import { SkipLink } from '$lib/components/shared';
	import { announceToScreenReader } from '$lib/utils/a11y';
	import { page } from '$app/stores';
	
	// Announce page changes to screen readers
	let previousPath = '';
	$: if (browser && $page.url.pathname !== previousPath) {
		previousPath = $page.url.pathname;
		// Announce page navigation (with slight delay for content load)
		setTimeout(() => {
			const pageTitle = document.title || 'Page';
			announceToScreenReader(`Navigated to ${pageTitle}`);
		}, 100);
	}

	export let showStatusBar = true;

	let resizeTimeout: ReturnType<typeof setTimeout>;

	// Global keyboard shortcuts
	function handleKeydown(event: KeyboardEvent) {
		// Ignore if typing in an input
		const target = event.target as HTMLElement;
		if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable) {
			// Still allow Cmd+K in inputs
			if ((event.metaKey || event.ctrlKey) && event.key === 'k') {
				event.preventDefault();
				navigationStore.toggleCommandPalette();
			}
			return;
		}

		// Command Palette: Cmd+K or Ctrl+K
		if ((event.metaKey || event.ctrlKey) && event.key === 'k') {
			event.preventDefault();
			navigationStore.toggleCommandPalette();
			return;
		}

		// Toggle Sidebar: [
		if (event.key === '[' && !$commandPaletteOpen) {
			event.preventDefault();
			if ($isMobile) {
				navigationStore.toggleSidebarMobile();
			} else {
				navigationStore.toggleSidebar();
			}
			return;
		}

		// Close mobile sidebar on Escape
		if (event.key === 'Escape' && $sidebarOpen) {
			event.preventDefault();
			navigationStore.closeSidebar();
			return;
		}
	}

	function handleResize() {
		if (browser) {
			// Debounce resize updates
			clearTimeout(resizeTimeout);
			resizeTimeout = setTimeout(() => {
				navigationStore.updateScreenSize(window.innerWidth);
			}, 100);
		}
	}

	onMount(() => {
		if (browser) {
			window.addEventListener('keydown', handleKeydown);
			window.addEventListener('resize', handleResize);
			// Initial size check
			navigationStore.updateScreenSize(window.innerWidth);
		}
	});

	onDestroy(() => {
		if (browser) {
			window.removeEventListener('keydown', handleKeydown);
			window.removeEventListener('resize', handleResize);
			clearTimeout(resizeTimeout);
		}
	});
</script>

<!-- Skip Links for keyboard navigation -->
<SkipLink 
	href="#main-content"
	text="Skip to main content"
	additionalLinks={[
		{ href: '#sidebar-nav', text: 'Skip to navigation' }
	]}
/>

<div class="flex h-screen bg-bg-primary dark:bg-dark-surface overflow-hidden">
	<!-- Desktop Sidebar -->
	{#if $isDesktop}
		<Sidebar collapsed={$sidebarCollapsed} />
	{/if}

	<!-- Mobile Sidebar Overlay -->
	{#if !$isDesktop}
		<Sidebar 
			collapsed={false} 
			isMobileOverlay={true}
			isOpen={$sidebarOpen}
			on:close={() => navigationStore.closeSidebar()}
		/>
	{/if}

	<!-- Main Content Area -->
	<div class="flex-1 flex flex-col min-w-0 overflow-hidden">
		<!-- Top Bar -->
		<TopBar />

		<!-- Page Content -->
		<main 
			id="main-content"
			tabindex="-1"
			class="flex-1 overflow-y-auto bg-bg-primary dark:bg-dark-surface focus:outline-none"
			class:pb-mobile-nav={$isMobile}
			aria-label="Main content"
		>
			<slot />
		</main>

		<!-- Status Bar (hidden on mobile) -->
		{#if showStatusBar && !$isMobile}
			<StatusBar />
		{/if}
	</div>
</div>

<!-- Mobile Bottom Navigation -->
<MobileNav />

<!-- Command Palette (global overlay) -->
<CommandPalette />

<style>
	/* Padding for mobile bottom nav */
	.pb-mobile-nav {
		padding-bottom: calc(64px + env(safe-area-inset-bottom, 0px));
	}
</style>
