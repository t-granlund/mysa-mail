<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { page } from '$app/stores';
	import { AuthGuard } from '$lib/components/auth';
	import { AppShell } from '$lib/components/layout';
	import { ShortcutsModal, ToastProvider } from '$lib/components/ui';
	import { UndoIndicator } from '$lib/components/undo';
	import { ComposeModal } from '$lib/components/compose';
	import { OfflineBanner, DemoModeBanner } from '$lib/components/error';
	import { ThemeProvider } from '$lib/theme';
	import { A11yProvider } from '$lib/components/shared';
	import { navigationStore } from '$lib/stores/navigation';
	import { briefStore, keyboardStore, composeStore } from '$lib/stores';
	import { loadAccounts } from '$lib/stores/accounts';
	import { KeyboardProvider } from '$lib/keyboard';
	import { setupGlobalUndoShortcut } from '$lib/undo';
	import { destroyApiCache } from '$lib/utils/cache';
	import type { ShortcutContext } from '$lib/keyboard/shortcuts';

	// Global undo shortcut cleanup
	let cleanupUndoShortcut: (() => void) | null = null;

	// Static page titles
	const pageTitles: Record<string, string> = {
		'/': 'Dashboard',
		'/today': 'Today',
		'/inbox': 'Inbox',
		'/triage': 'Triage Queue',
		'/rules': 'Rules',
		'/subscriptions': 'Subscriptions',
		'/automations': 'Automations',
		'/receipts': 'Receipts',
		'/groups': 'Groups',
		'/changelog': 'Change Log',
		'/launch': 'Launch Guide',
		'/settings': 'Settings',
		'/search': 'Search',
		'/buckets': 'Groves'
	};

	// Bucket name mapping
	const bucketNames: Record<string, string> = {
		'work-primary': 'Work Primary',
		work_primary: 'Work Primary',
		work_brand_a: 'Work Brand A',
		'work-brand-b': 'Work Brand B',
		work_brand_b: 'Work Brand B',
		work_brand_c: 'Work Brand C',
		'subscriptions-review': 'Subscriptions (Review)',
		subscriptions_review: 'Subscriptions (Review)',
		'subscriptions-kept': 'Subscriptions (Kept)',
		subscriptions_kept: 'Subscriptions (Kept)',
		'automations-low-priority': 'Low Priority',
		automations_low_priority: 'Low Priority',
		'automations-needs-review': 'Needs Review',
		automations_needs_review: 'Needs Review',
		'receipts-invoices': 'Receipts & Invoices',
		receipts_invoices: 'Receipts & Invoices',
		reference: 'Reference',
		archive: 'Archive'
	};

	// Get title for a path (handles dynamic routes)
	function getTitleForPath(path: string): string {
		// Check static titles first
		if (pageTitles[path]) return pageTitles[path];

		// Handle dynamic bucket routes
		const bucketMatch = path.match(/^\/buckets\/([^/]+)$/);
		if (bucketMatch) {
			const bucket = bucketMatch[1];
			return (
				bucketNames[bucket] ?? bucket.replace(/[-_]/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
			);
		}

		// Handle message detail routes
		if (path.startsWith('/messages/')) return 'Message';

		// Handle group detail routes
		if (path.match(/^\/groups\/[^/]+$/)) return 'Conversation';

		return 'Mysa Mail';
	}

	// Map routes to keyboard contexts
	const pageContexts: Record<string, ShortcutContext> = {
		'/': 'global',
		'/today': 'global',
		'/inbox': 'list',
		'/triage': 'triage',
		'/rules': 'list',
		'/subscriptions': 'list',
		'/automations': 'list',
		'/receipts': 'list',
		'/groups': 'list',
		'/changelog': 'list',
		'/launch': 'global'
	};

	// Update page title and keyboard context based on route
	$: {
		const path = $page.url.pathname;
		const title = getTitleForPath(path);
		navigationStore.setPageTitle(title);
		navigationStore.setRoute(path);

		// Set keyboard context based on route
		let context: ShortcutContext = 'global';
		if (path.startsWith('/messages/')) {
			context = 'message';
		} else {
			context = pageContexts[path] ?? 'global';
		}
		keyboardStore.setContext(context);
	}

	onMount(() => {
		// Load initial data
		briefStore.load();

		// Load accounts for account switcher
		loadAccounts();

		// Set up global undo keyboard shortcut (Ctrl+Z / ⌘Z)
		cleanupUndoShortcut = setupGlobalUndoShortcut();
	});

	onDestroy(() => {
		// Clean up undo shortcut listener
		if (cleanupUndoShortcut) {
			cleanupUndoShortcut();
		}
		// Clean up API cache interval to prevent memory leaks
		destroyApiCache();
	});
</script>

<ThemeProvider>
	<A11yProvider>
		<!-- Offline indicator banner -->
		<OfflineBanner position="top" />

		<!-- Demo mode indicator -->
		<DemoModeBanner />

		<AuthGuard>
			<KeyboardProvider>
				<AppShell>
					<slot />
				</AppShell>
				<ShortcutsModal />
				<ToastProvider />
				<UndoIndicator position="bottom-left" />

				<!-- Global Compose Modal -->
				<ComposeModal
					bind:open={$composeStore.isOpen}
					mode={$composeStore.mode}
					replyToMessage={$composeStore.replyToMessage}
					existingDraft={$composeStore.existingDraft}
					on:close={() => composeStore.close()}
					on:sent={() => composeStore.reset()}
				/>
			</KeyboardProvider>
		</AuthGuard>
	</A11yProvider>
</ThemeProvider>
